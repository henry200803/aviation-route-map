"""Compare season-level Australian multi-stop approvals to actual ticketed paths.

An approval is a review trigger only. It never creates a routable itinerary.
Input is either the Department's PDF (pdftotext -layout) or page-numbered
text lines separated by tabs. Without a local source, use the pinned list
of airport-code chains and source page numbers.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE / "approval_paths.csv"
CANDIDATE = re.compile(
    r"^(?:[A-Z]\)\s+)?\d+(?:\s*-\s*\d+)?\s+(?:[ABE]\d|ATR|DHC|Boeing)"
    r".*?\b([A-Z]{3}(?:-[A-Z]{3}){2,})\b",
    re.IGNORECASE,
)
INACTIVE = {
    # See the source's route-specific effective ranges, not its seasonal maxima.
    "IST-KUL-SYD": "zero since 2026-11-01 · p32",
    "DOH-ADL-AKL": "zero since 2026-12-13 · p26",
    "SYD-PER-CDG": "zero until 2027-01-30 · p9",
    "MEL-PER-LHR": "zero until 2027-01-30 · p34 (outbound)",
}


def read_text(path: Path):
    if path.suffix.lower() == ".pdf":
        text = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"],
            check=True,
            capture_output=True,
        ).stdout.decode("utf-8")
        for page, lines in enumerate(text.split("\f"), start=1):
            for line in lines.splitlines():
                yield page, line.strip()
    else:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            page, content = line.split("\t", 1)
            yield int(page), content.strip()


def extract(entries) -> dict[str, list[int]]:
    paths = defaultdict(list)
    for page, line in entries:
        clean = " ".join(line.replace("–", "-").split())
        if "SCHEDULED FREIGHT SERVICES" in clean.upper():
            break
        match = CANDIDATE.search(clean)
        if match:
            paths[match[1].upper()].append(page)
    return dict(sorted(paths.items()))


def manifest():
    with MANIFEST.open(encoding="utf-8") as f:
        return {
            r["path"]: list(map(int, r["pages"].split("|"))) for r in csv.DictReader(f)
        }


def known_paths():
    found = defaultdict(set)
    for path in (ROOT / "data" / "verified").glob("*/schedules.json"):
        data = json.loads(path.read_bytes())
        if data["week"] != "2026-12-14":
            continue
        for route in data["routes"]:
            for flight in route["flights"]:
                if not flight.get("via"):
                    continue
                chain = "-".join([route["from"], *flight["via"], route["to"]])
                found[chain].add(flight["number"])
    return found


def audit(approvals, known):
    for path, pages in approvals.items():
        locations = path.split("-")
        reverse = "-".join(reversed(locations))
        forward = sorted(known.get(path, ()))
        backward = sorted(known.get(reverse, ()))
        if len(locations) > 3:
            status = "rotation"
        elif path in INACTIVE:
            status = "out_of_week"
        elif forward and backward:
            status = "listed_both"
        elif forward or backward:
            status = "listed_one"
        else:
            status = "review"
        yield {
            "path": path,
            "pages": pages,
            "status": status,
            "forward": forward,
            "backward": backward,
            "note": INACTIVE.get(path, ""),
        }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--source", type=Path, help="Official PDF or page-numbered text file"
    )
    p.add_argument(
        "--json", action="store_true", help="Emit the full review queue as JSON"
    )
    p.add_argument(
        "--check", action="store_true", help="Fail if the supplied source differs"
    )
    opts = p.parse_args()
    baseline = manifest()
    approved = extract(read_text(opts.source)) if opts.source else baseline
    if opts.check and approved != baseline:
        raise SystemExit(
            "Unmatched approval rows. Inspect PDF layout and edition before updating the list."
        )
    report = list(audit(approved, known_paths()))
    if opts.json:
        print(json.dumps(report, indent=2))
        return
    print(
        f"{sum(map(len, approved.values()))} approval rows · {len(approved)} ordered paths"
    )
    for row in report:
        print(
            f"{row['status']:14} {row['path']:20} p{','.join(map(str, row['pages']))} "
            f"{','.join(row['forward']) or '-'} / {','.join(row['backward']) or '-'} {row['note']}"
        )


if __name__ == "__main__":
    main()
