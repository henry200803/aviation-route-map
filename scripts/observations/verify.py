"""Validate the committed CSV using only Python's standard library."""

from __future__ import annotations

import argparse
import csv
from datetime import date
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HEADER = ["from", "to", "airline", "number", "days", "type", "departs"]
TIME = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")
DAY = re.compile("[1-7]+")
TYPE = re.compile("[A-Z0-9]{2,4}")
CALL = re.compile("[A-Z]{3}[0-9][A-Z0-9]{0,4}")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(folder: Path) -> None:
    period = read_json(folder / "period.json")
    release = read_json(HERE / "release.json")
    if date.fromisoformat(period["week"]).weekday() != 0 or any(
        release[key] != period[key] for key in ("week", "source", "title", "license")
    ):
        raise ValueError("Inconsistent observation period or source")

    airport_codes = {a["iata"] for a in read_json(ROOT / "public/data/airports.json")}
    carriers = {a["icao"] for a in read_json(ROOT / "public/data/carriers.json")}
    with (HERE / "operators.csv").open(encoding="utf8", newline="") as stream:
        eligible = {row["icao"] for row in csv.DictReader(stream)}
    known_freight = {"FDX", "UPS", "GTI", "GEC", "CAO", "CKK", "CSS", "CJT", "BCS"}
    if eligible & known_freight:
        raise ValueError("Freight-only operator in passenger allowlist")

    network = read_json(ROOT / "data/network/network.json")["airports"]
    active = {(a, b) for a, obj in network.items() for b in obj["destinations"]}
    covered, operators = set(), set()
    total = timed = current = timed_current = 0
    previous = (None, None, None, None)
    weekdays = set()
    all_days = set()
    with (folder / "weekly.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != HEADER:
            raise ValueError("Unexpected CSV header")
        for line, row in enumerate(rows, 2):
            a, b, op, call, days, equipment, departs = row
            key = (a, b, op, call)
            if key != previous:
                if previous[0] and key < previous:
                    raise ValueError(f"Unsorted callsign group at line {line}")
                weekdays.clear()
                previous = key
            times = departs.split("|")
            if not (
                a != b and a in airport_codes and b in airport_codes
                and op in carriers and op in eligible
                and CALL.fullmatch(call) and call.startswith(op)
                and TYPE.fullmatch(equipment)
                and DAY.fullmatch(days) and list(days) == sorted(set(days))
                and weekdays.isdisjoint(days)
                and len(times) == len(days)
                and all(not value or TIME.fullmatch(value) for value in times)
            ):
                raise ValueError(f"Invalid or duplicate service at line {line}: {row}")
            weekdays.update(days)
            all_days.update(days)
            covered.add((a, b))
            operators.add(op)
            total += len(days)
            timed += sum(map(bool, times))
            if (a, b) in active:
                current += len(days)
                timed_current += sum(map(bool, times))
    if len(all_days) != 7 or not 0 < timed_current <= current <= total:
        raise ValueError("Incomplete sample or missing current network")
    print(f"{total:,} observations · {timed:,} times · {len(covered):,} routes · {len(operators)} operators")
    print(f"On listed routes: {current:,} observations · {timed_current:,} times · {len(active & covered):,} routes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=ROOT / "data/observations")
    check(parser.parse_args().folder)
