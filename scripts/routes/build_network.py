"""Build the directed airport network from two licensed WhatFliesWhere CSVs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo


DATA = Path(__file__).resolve().parents[2] / "data" / "network"
SOURCE = "https://whatflieswhere.com/data/routes"
FILES = ("airports.csv", "routes.csv")
CORRECTIONS = Path(__file__).with_name("corrections.json")


def read_rows(blob: bytes, name: str, fields: set[str]):
    reader = csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline=""), strict=True)
    if not fields.issubset(reader.fieldnames or []):
        raise ValueError(f"{name} must contain {sorted(fields)}")
    for row in reader:
        if None in row or any(not row[k] for k in fields):
            raise ValueError(f"Missing or extra values at {name}:{reader.line_num}")
        yield row


def apply_corrections(airports: dict, as_of: str) -> None:
    """Apply reviewed, dated exceptions only to the snapshot checked."""
    records = json.loads(CORRECTIONS.read_text(encoding="utf-8"))
    for item in records.get(as_of, []):
        if not item.get("sources") or not item.get("reason"):
            raise ValueError(f"Missing evidence for a correction on {as_of}")
        for route in item["exclude"]:
            origin, target = route.split("-")
            if origin not in airports or target not in airports[origin]["destinations"]:
                raise ValueError(f"Check exclusion {route} against the source CSV")
            airports[origin]["destinations"].remove(target)
        for code in item.get("withholdWeekly", []):
            airports[code]["weekly"] = None


def build(inputs: dict[str, bytes]) -> dict:
    airports = {}
    dates = set()
    for row in read_rows(
        inputs["airports.csv"],
        "airports.csv",
        {"iata", "as_of", "weekly_departures", "seasonal_destinations", "through_only_destinations"},
    ):
        code = row["iata"]
        if not re.fullmatch("[A-Z]{3}", code) or code in airports:
            raise ValueError(f"Invalid or duplicate airport {code!r}")
        for field in ("weekly_departures", "seasonal_destinations", "through_only_destinations"):
            if not re.fullmatch("[0-9]+", row[field]):
                raise ValueError(f"Invalid {field} for {code}")
        dates.add(row["as_of"])
        airports[code] = row

    # EuroAirport is a single airfield marketed under two codes. Require the
    # ICAO match before combining, in case upstream ever reassigns either IATA.
    if "MLH" in airports and any(
        airports.get(code, {}).get("icao") != "LFSB" for code in ("BSL", "MLH")
    ):
        raise ValueError("Review the BSL/MLH alias before importing this snapshot")

    def canonical(code: str) -> str:
        return "BSL" if code == "MLH" else code

    seen = set()
    destinations = defaultdict(set)
    for row in read_rows(
        inputs["routes.csv"], "routes.csv", {"from_iata", "to_iata", "as_of"}
    ):
        origin, target = row["from_iata"], row["to_iata"]
        if origin not in airports or target not in airports:
            raise ValueError(f"Unknown endpoint in {origin}-{target}")
        if canonical(origin) == canonical(target) or (origin, target) in seen:
            raise ValueError(f"Self-loop or duplicate route {origin}-{target}")
        seen.add((origin, target))
        dates.add(row["as_of"])
        destinations[canonical(origin)].add(canonical(target))

    if not seen or len(dates) != 1:
        raise ValueError("Both CSVs must have rows from one common date")
    as_of = dates.pop()
    if date.fromisoformat(as_of).isoformat() != as_of:
        raise ValueError(f"Invalid snapshot date {as_of!r}")

    network = {}
    for code in sorted(airports):
        key = canonical(code)
        entry = network.setdefault(key, {
            "weekly": 0, "seasonal": 0, "throughOnly": 0,
            "destinations": sorted(destinations[key]),
        })
        entry["weekly"] += int(airports[code]["weekly_departures"])
        entry["seasonal"] += int(airports[code]["seasonal_destinations"])
        entry["throughOnly"] += int(airports[code]["through_only_destinations"])
    apply_corrections(network, as_of)
    return {"date": as_of, "source": SOURCE, "airports": network}


def unpack(path: Path) -> dict[str, bytes]:
    with ZipFile(path) as archive:
        return {name: archive.read(name) for name in FILES}


def archive_csv(inputs: dict[str, bytes], as_of: str, folder: Path) -> Path:
    target = folder / f"whatflieswhere-{as_of}.zip"
    if target.exists():
        if unpack(target) != inputs:
            raise ValueError(f"Refusing to replace a different snapshot at {target}")
        return target
    credit = (
        f"WhatFliesWhere, {as_of}\n"
        "Airport data https://whatflieswhere.com/data\n"
        f"Flight routes {SOURCE}\n"
        "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/\n"
        "Both CSVs are unmodified. No endorsement is implied.\n\n"
        "SHA-256\n"
    )
    for name in FILES:
        credit += f"{hashlib.sha256(inputs[name]).hexdigest()}  {name}\n"
    day = date.fromisoformat(as_of)
    with ZipFile(target, "x") as archive:
        for name, blob in {**inputs, "CREDIT.txt": credit.encode()}.items():
            info = ZipInfo(name, (day.year, day.month, day.day, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, blob, compress_type=ZIP_DEFLATED, compresslevel=9)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--snapshot", type=Path, help="Use this ZIP instead of the newest one")
    sources.add_argument(
        "--import-csv", type=Path, metavar="DIR",
        help="Validate and archive airports.csv and routes.csv from DIR",
    )
    parser.add_argument("--check", action="store_true", help="Check network.json without writing")
    args = parser.parse_args()
    if args.import_csv:
        inputs = {name: (args.import_csv / name).read_bytes() for name in FILES}
    else:
        snapshot = args.snapshot or max(DATA.glob("whatflieswhere-????-??-??.zip"), default=None)
        if not snapshot:
            parser.error("No local snapshot. Use --import-csv DIR first.")
        inputs = unpack(snapshot)
    network = build(inputs)
    output = DATA / "network.json"
    payload = (json.dumps(network, separators=(",", ":")) + "\n").encode()
    if args.check:
        if output.read_text(encoding="utf-8") != payload.decode():
            parser.error(f"{output} differs from the snapshot. Rebuild with this script.")
    else:
        DATA.mkdir(parents=True, exist_ok=True)
        if args.import_csv:
            archive_csv(inputs, network["date"], DATA)
        output.write_bytes(payload)
    airports = network["airports"]
    routes = sum(len(item["destinations"]) for item in airports.values())
    weekly = sum(item["weekly"] for item in airports.values() if item["weekly"] is not None)
    print(f"{network['date']} | {len(airports):,} airports | {routes:,} directed routes | "
          f"{weekly:,} reported departures in 7 days (known totals only)")


if __name__ == "__main__":
    try:
        main()
    except (BadZipFile, KeyError, OSError, ValueError, csv.Error) as exc:
        sys.exit(f"Cannot build network: {exc}")
