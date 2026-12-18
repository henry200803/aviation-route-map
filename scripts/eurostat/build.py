"""Build a historical country-pair cross-check from Eurostat's avia_paocc table."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESTINATION = ROOT / "data/eurostat"
SNAPSHOT = DESTINATION / "avia_paocc-2026-12-03.csv.gz"
OUTPUT = DESTINATION / "country.json"
ARCHIVE_SOURCE = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_paocc"
    "?format=JSON&lang=EN&freq=M&unit=FLIGHT&tra_meas=CAF_PAS_DEP"
    "&tra_meas=CAF_PAS_ARR&sinceTimePeriod=2026-06&untilTimePeriod=2026-10"
)
SOURCE = (
    "https://ec.europa.eu/eurostat/databrowser/view/avia_paocc/default/table?lang=en"
)
RELEASE = "2026-12-03T23:00:00+0100"
ACCESS_DATE = "2026-12-18"
MONTHS = tuple(f"2026-{month:02}" for month in range(6, 11))
MEASURES = {"CAF_PAS_DEP", "CAF_PAS_ARR"}
SCHEDULES = ("SCHED", "NSCHED", "UNK", "TOTAL")
HEADERS = ("time", "tra_meas", "geo", "partner", *SCHEDULES)
# Both endpoints must pass this allow-list. See docs/eurostat.md for the reuse
# conditions and why the public extract is narrower than the source table.
EU = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK"
EFTA = "CH IS NO LI"
CANDIDATES = "AL BA MD ME MK RS TR UA"
COUNTRIES = frozenset((EU + " " + EFTA + " " + CANDIDATES).split())
ALIASES = {"EL": "GR", "UK": "GB"}
SNAPSHOT_SHA = "0536bd826796f4f642d00767ea83f3f42ce9445c97208a89a4e4a382718d1c24"


def check(predicate: bool, reason: str) -> None:
    if not predicate:
        raise ValueError(reason)


def extract(data: dict) -> bytes:
    """Keep only eligible published cells and preserve the four schedule columns."""
    check(data.get("source") == "ESTAT", "Unexpected source")
    check(data["extension"]["id"] == "AVIA_PAOCC", "Wrong data table")
    check(data["updated"] == RELEASE, "Upstream changed. Review the new edition first.")
    dims = data["id"]
    check(
        dims == ["freq", "unit", "tra_meas", "schedule", "partner", "geo", "time"],
        "Unexpected JSON-stat dimensions",
    )
    axes = []
    for dim, size in zip(dims, data["size"], strict=True):
        positions = data["dimension"][dim]["category"]["index"]
        check(sorted(positions.values()) == list(range(size)), f"Malformed {dim} axis")
        axes.append(sorted(positions, key=positions.get))
    check(
        axes[:2] == [["M"], ["FLIGHT"]], "Only monthly counts of flights are permitted"
    )
    check(set(axes[2]) == MEASURES, "Expected passenger flight stages by direction")
    check(set(axes[3]) == set(SCHEDULES), "Missing scheduled classification")
    check(tuple(axes[-1]) == MONTHS, "Wrong publication window")
    values = {}
    for index, count in data["value"].items():
        key = int(index)
        coordinates = []
        for categories in reversed(axes):
            key, pos = divmod(key, len(categories))
            coordinates.append(categories[pos])
        check(key == 0 and int(index) >= 0, "Out-of-bounds JSON-stat cell")
        month, reporter, partner, schedule, measure, _, _ = coordinates
        reporter = ALIASES.get(reporter, reporter)
        partner = ALIASES.get(partner, partner)
        if reporter not in COUNTRIES or partner not in COUNTRIES or partner == reporter:
            continue
        check(
            not data.get("status", {}).get(index),
            f"Flagged field {index}. Review this release.",
        )
        check(
            type(count) is int and count >= 0, f"Invalid flight-stage count at {index}"
        )
        group = values.setdefault((month, measure, reporter, partner), {})
        check(schedule not in group, f"Repeated observation at {index}")
        group[schedule] = count
    text = io.StringIO(newline="")
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(HEADERS)
    for identity, group in sorted(values.items()):
        check(set(group) == set(SCHEDULES), f"Incomplete record for {identity}")
        writer.writerow([*identity, *(group[k] for k in SCHEDULES)])
    return text.getvalue().encode()


def summarize(raw: bytes) -> dict:
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    check(tuple(reader.fieldnames or []) == HEADERS, "Wrong input headers")
    seen = set()
    latest = {}
    for row in reader:
        date, measure, reporter, partner = (row[k] for k in HEADERS[:4])
        identity = (date, measure, reporter, partner)
        check(identity not in seen, f"Duplicate {identity}")
        seen.add(identity)
        check(
            date in MONTHS and measure in MEASURES,
            f"Invalid date or measure {identity}",
        )
        check(
            reporter in COUNTRIES and partner in COUNTRIES and reporter != partner,
            f"Out-of-scope market {identity}",
        )
        check(
            all(re.fullmatch(r"[0-9]+", row[k]) for k in SCHEDULES),
            f"Invalid count {identity}",
        )
        scheduled, charter, unknown, total = (int(row[k]) for k in SCHEDULES)
        check(
            scheduled + charter + unknown == total,
            f"Broken schedule partition {identity}",
        )
        outgoing = measure == "CAF_PAS_DEP"
        pair = (reporter, partner) if outgoing else (partner, reporter)
        # Prefer an origin declaration if both ends report the same month.
        # An explicit zero displaces an older positive observation too.
        if pair not in latest or (date, outgoing) > latest[pair][:2]:
            latest[pair] = date, outgoing, scheduled

    routes = []
    for (origin, destination), (date, outgoing, scheduled) in sorted(latest.items()):
        if not scheduled:
            continue
        routes.append(
            {
                "from": origin,
                "to": destination,
                "month": date,
                "reporting": "departure" if outgoing else "arrival",
                "operators": [{"airline": "", "type": "", "departures": scheduled}],
            }
        )
    check(bool(routes), "No observed flights")
    return {
        "month": max(item["month"] for item in routes),
        "source": SOURCE,
        "title": "Eurostat · avia_paocc",
        "accessed": ACCESS_DATE,
        "routes": routes,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--check", action="store_true", help="verify published files without writing"
    )
    options = ap.add_mutually_exclusive_group()
    options.add_argument(
        "--fetch", action="store_true", help="reproduce this exact snapshot online"
    )
    options.add_argument(
        "--input", type=Path, help="use a saved Eurostat JSON-stat API response"
    )
    args = ap.parse_args()
    if args.fetch:
        with urllib.request.urlopen(ARCHIVE_SOURCE, timeout=60) as response:
            raw = extract(json.load(response))
    elif args.input:
        raw = extract(json.loads(args.input.read_bytes()))
    else:
        raw = gzip.decompress(SNAPSHOT.read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    check(digest == SNAPSHOT_SHA, f"Review changed source extract, sha256={digest}")
    summary = summarize(raw)
    data = (
        json.dumps(summary, ensure_ascii=False, separators=(",", ":")) + "\n"
    ).encode()
    if args.check:
        check(gzip.decompress(SNAPSHOT.read_bytes()) == raw, "Source snapshot differs")
        check(OUTPUT.read_bytes() == data, "country.json is stale")
    else:
        DESTINATION.mkdir(parents=True, exist_ok=True)
        if args.fetch or args.input:
            with (
                SNAPSHOT.open("wb") as output,
                gzip.GzipFile(
                    filename="", fileobj=output, mode="wb", mtime=0
                ) as archive,
            ):
                archive.write(raw)
        OUTPUT.write_bytes(data)
    by_month = Counter(row["month"] for row in summary["routes"])
    print(
        f"{len(summary['routes'])} directional country pairs, {dict(sorted(by_month.items()))}"
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
