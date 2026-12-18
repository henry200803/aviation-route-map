"""Build the airline directory, check joins, and optionally verify remote icons."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CATALOG = HERE / "catalog.csv"
OUTPUT = ROOT / "public/data/carriers.json"
FIELDS = ("iata", "icao", "name", "nameZh", "logo", "website")
# Keep the usual passenger brand first when a two-character code is shared.
PRIMARY = {
    "BA": "BAW", "CA": "CCA", "E4": "ENT", "EI": "EIN",
    "FJ": "FJI", "PD": "POE", "QF": "QFA",
}


def check_url(value: str) -> None:
    parts = urlsplit(value)
    if (
        parts.scheme != "https" or parts.port not in (None, 443)
        or parts.username is not None or parts.password is not None
        or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", parts.hostname or "")
        or re.search(r"[\s\\]", value) or not value.isascii()
    ):
        raise ValueError(f"Invalid HTTPS reference {value!r}")


def read_catalog() -> tuple[list[dict], dict[str, dict]]:
    """The first match wins, just as in src/data/load.ts."""
    with CATALOG.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        raise ValueError("Empty airline catalog")
    by_code = {}
    digests = {}
    for n, row in enumerate(rows, start=2):
        if None in row or any(row.get(k) is None for k in (*FIELDS, "wikidata", "sha256")):
            raise ValueError(f"Malformed {CATALOG.name} line {n}")
        iata, icao = row["iata"], row["icao"]
        where = f"{CATALOG.name} line {n} ({iata}/{icao})"
        if (
            not (iata or icao)
            or (iata and not re.fullmatch(r"[A-Z0-9]{2}", iata))
            or (icao and not re.fullmatch(r"[A-Z]{3}", icao))
            or icao in by_code
            or (iata and iata in by_code and (iata not in PRIMARY or not icao))
            or (row["wikidata"] and not re.fullmatch(r"Q\d+", row["wikidata"]))
            or not row["name"].strip()
            or not re.search("[\u3400-\u9fff]", row["nameZh"])
        ):
            raise ValueError(f"Bad or duplicate code, identifier or label at {where}")
        if (bool(row["logo"]) != bool(row["sha256"])) or (
            row["sha256"] and not re.fullmatch(r"[0-9a-f]{64}", row["sha256"])
        ):
            raise ValueError(f"Expected a SHA-256 for each logo at {where}")
        if row["logo"] and digests.setdefault(row["logo"], row["sha256"]) != row["sha256"]:
            raise ValueError(f"Conflicting image digests at {where}")
        for field in ("logo", "website"):
            if row[field]:
                check_url(row[field])
        for code in (iata, icao):
            if code:
                by_code.setdefault(code, row)
    for iata, icao in PRIMARY.items():
        if by_code.get(iata, {}).get("icao") != icao:
            raise ValueError(f"Expected {iata} to resolve to {icao}")
    return rows, by_code


def check_joins(by_code: dict[str, dict]) -> None:
    """Use operating carrier identifiers, never derive them from flight numbers."""
    scheduled = Counter()
    for path in sorted((ROOT / "data/verified").glob("*/schedules.json")):
        schedules = json.loads(path.read_bytes())
        for route in schedules["routes"]:
            for flight in route["flights"]:
                scheduled[flight["airline"]] += 1
    observed = ROOT / "scripts/observations/operators.csv"
    codes = set(scheduled)
    if observed.is_file():
        with observed.open(encoding="utf-8-sig", newline="") as source:
            codes.update(row["icao"] for row in csv.DictReader(source))
    missing = sorted(codes.difference(by_code))
    if missing:
        raise ValueError("Unknown operators: " + ", ".join(missing))
    if scheduled:
        identified = sum(n for code, n in scheduled.items() if by_code[code]["logo"])
        print(f"{len(codes)} operator keys resolved. "
              f"{identified:,}/{sum(scheduled.values()):,} timetable rows have an icon URL.")


def serialize(rows: list[dict]) -> str:
    lines = []
    layouts = json.loads((HERE / "appearance.json").read_bytes())
    for row in rows:
        record = {k: row[k] for k in FIELDS if row[k] or k in ("iata", "icao")}
        digest = row['sha256'][:16]
        if digest in layouts:
            record["mark"] = dict(id=digest, **layouts[digest])
        lines.append(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    return "[\n  " + ",\n  ".join(lines) + "\n]\n"


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def probe(item: tuple[str, dict]) -> str:
    """Read a bounded response into memory. No brand artwork is saved."""
    url, row = item
    key = row["icao"] or row["iata"]
    limit = 1 << 20
    try:
        request = Request(url, headers={"User-Agent": "AirAtlas/1.0 (brand-link verification)"})
        with build_opener(SecureRedirect()).open(request, timeout=12) as response:
            if response.headers.get_content_maintype() != "image":
                return f"{key} non-image response at {url}"
            data = response.read(limit + 1)
            if not 0 < len(data) <= limit:
                return f"{key} empty or oversized image at {url}"
        digest = hashlib.sha256(data).hexdigest()
        if digest != row["sha256"]:
            return f"{key} changed content at {url} (now {digest})"
    except (HTTPException, OSError, ValueError) as exc:
        return f"{key} could not verify {url} ({exc})"
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the generated JSON without writing")
    parser.add_argument("--probe", nargs="*", metavar="CODE",
                        help="check linked images online for these codes, or all if none supplied")
    args = parser.parse_args()
    rows, by_code = read_catalog()
    check_joins(by_code)
    text = serialize(rows)
    if args.check or args.probe is not None:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != text:
            raise ValueError("Stale directory. Run python scripts/carriers/build.py")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with OUTPUT.open("w", encoding="utf-8", newline="\n") as dest:
            dest.write(text)
    print(f"{len(rows)} operators, {sum(bool(r['logo']) for r in rows)} icon references.")
    if args.probe is not None:
        codes = {c.upper() for c in args.probe}
        missing = codes.difference(by_code)
        if missing:
            raise ValueError("Unknown codes: " + ", ".join(sorted(missing)))
        selected = [by_code[c] for c in sorted(codes)] if codes else rows
        images = {r["logo"]: r for r in selected if r["logo"]}
        with ThreadPoolExecutor(max_workers=4) as pool:
            errors = [err for err in pool.map(probe, images.items()) if err]
        print(f"Checked {len(images)} distinct image URLs, {len(errors)} failures or changes.")
        for error in errors:
            print(error, file=sys.stderr)
        return int(bool(errors))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
