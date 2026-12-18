"""Check the eight-week estimate artifact without the source Parquet or DuckDB."""

import argparse
import csv
from datetime import date, timedelta
from pathlib import Path

from verify import CALL, DAY, HEADER, HERE, ROOT, TIME, TYPE, read_json


def check(folder: Path) -> None:
    period = read_json(folder / "period.json")
    release = read_json(HERE / "release.json")
    start, end = (date.fromisoformat(period[key]) for key in ("start", "end"))
    if (
        start.weekday() != 0 or end - start != timedelta(days=55) or period["weeks"] != 8
        or end != date.fromisoformat(release["week"]) + timedelta(days=6)
        or any(period[key] != release[key] for key in ("source", "title", "license"))
    ):
        raise ValueError("Estimate period is inconsistent with the source")
    network = read_json(ROOT / "data/network/network.json")["airports"]
    pairs = {(a, b) for a, record in network.items() for b in record["destinations"]}
    carriers = {a["icao"] for a in read_json(ROOT / "public/data/carriers.json")}
    with (HERE / "operators.csv").open(encoding="utf8", newline="") as stream:
        carriers &= {row["icao"] for row in csv.DictReader(stream)}

    covered = set()
    operators = set()
    weekdays = set()
    observed_days = set()
    previous = None
    total = timed = strong = moderate = limited = 0
    with (folder / "weekly.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != HEADER + ["support"]:
            raise ValueError("Unexpected estimate CSV header")
        for line, row in enumerate(rows, 2):
            a, b, op, call, days, equipment, departs, evidence = row
            key = (a, b, op, call)
            if key != previous:
                if previous and key < previous:
                    raise ValueError(f"Unsorted callsign group at line {line}")
                previous = key
                weekdays.clear()
            times, counts = departs.split("|"), evidence.split("|")
            if not (
                (a, b) in pairs and op in carriers
                and CALL.fullmatch(call) and call.startswith(op)
                and TYPE.fullmatch(equipment)
                and DAY.fullmatch(days) and list(days) == sorted(set(days))
                and weekdays.isdisjoint(days)
                and len(days) == len(times) == len(counts)
                and all(not value or TIME.fullmatch(value) for value in times)
                and all(len(v) == 1 and v in "345678" for v in counts)
            ):
                raise ValueError(f"Invalid or duplicate estimate at line {line}: {row}")
            weekdays.update(days)
            observed_days.update(days)
            operators.add(op)
            covered.add((a, b))
            total += len(days)
            timed += sum(map(bool, times))
            strong += sum(v in "678" for v in counts)
            moderate += sum(v in "45" for v in counts)
            limited += counts.count("3")
    if len(observed_days) != 7 or not 0 < timed <= total or strong + moderate + limited != total:
        raise ValueError("Incomplete estimate or invalid support totals")
    print(f"{total:,} estimated slots · {len(covered):,} routes · {len(operators)} operators · {timed:,} times")
    print(f"6–8 weeks: {strong:,} · 4–5: {moderate:,} · 3: {limited:,}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=ROOT / "data/estimates")
    check(parser.parse_args().folder)
