"""Rebuild selected scheduled passenger services from the reviewed one-stop ledger.

Only service rows backed by separate sales evidence belong in services.csv.
The Australian approval summary is useful for discovery, never for adding flights.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEST = ROOT / "data" / "verified" / "au-through" / "schedules.json"
WEEK = "2026-12-14"

# UTC offsets for these airports for the pinned week. No transitions occur here.
OFFSETS = {
    "AY": {"HEL": 2, "BKK": 7, "MEL": 11},
    "QR": {"DOH": 3, "MEL": 11, "AKL": 13, "CBR": 11},
    "EK": {"DXB": 4, "SYD": 11, "CHC": 13},
    "OD": {"KUL": 8, "DPS": 8, "MEL": 11, "SYD": 11, "BNE": 10, "PER": 8},
    "JQ": {
        "SIN": 8,
        "DPS": 8,
        "NTL": 11,
        "MCY": 10,
        "ADL": 10.5,
        "PER": 8,
        "MEL": 11,
        "CNS": 10,
        "RAR": -10,
        "SYD": 11,
        "AKL": 13,
    },
    "QF": {"SYD": 11, "AKL": 13, "APW": 13},
}


def clock(value: str) -> tuple[str, int]:
    text, offset = value[:5], value[5:]
    h, m = [int(i) for i in text.split(":")]
    if text != f"{h:02}:{m:02}" or not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError("Invalid local time")
    return text, int(offset or 0)


def shift(days: str, extra_days: int) -> str:
    return "".join(sorted(str((int(day) - 1 + extra_days) % 7 + 1) for day in days))


def absolute_time(airport: str, time: tuple[str, int], carrier: str) -> int:
    h, m = map(int, time[0].split(":"))
    return int((time[1] * 24 + h - OFFSETS[carrier][airport]) * 60) + m


def expand(r: dict) -> list[tuple]:
    path = r["path"].split("-")
    flight, days = r["number"], r["days"]
    carrier = flight[:2]
    if not days or days != "".join(sorted(set(days))) or set(days) - set("1234567"):
        raise ValueError(f"Invalid days for {flight}")
    if r["full_market"] not in {"yes", "no"}:
        raise ValueError(f"Check coverage for {flight}")
    if len(path) == 2 and r["commercial_legs"] == "nonstop":
        a, c = path
        dep, arr = clock(r["out"]), clock(r["inbound"])
        minutes = absolute_time(c, arr, carrier) - absolute_time(a, dep, carrier)
        if (
            not 0 < minutes < 18 * 60
            or dep[1] != 0
            or r["stop_arrive"]
            or r["stop_leave"]
        ):
            raise ValueError(f"Check nonstop record for {flight}")
        return [(a, c, None, dep, arr, r["full_market"] == "yes")]
    a, b, c = path
    if r["commercial_legs"] not in {"1", "2", "12"}:
        raise ValueError(f"Check commercial sector evidence for {flight}")
    dep, first, second, arr = [
        clock(r[name]) for name in ("out", "stop_arrive", "stop_leave", "inbound")
    ]
    route = [(a, dep), (b, first), (b, second), (c, arr)]
    utc = [absolute_time(airport, time, carrier) for airport, time in route]
    if not all(0 < end - start < 18 * 60 for start, end in pairwise(utc)):
        raise ValueError(f"Bad time sequence on {flight}")
    if not 30 <= utc[2] - utc[1] <= 240:
        raise ValueError(f"Unexpected stop time on {flight}")
    if dep[1] != 0 or second[1] and days != "1234567":
        raise ValueError(f"Review edge-of-week continuation on {flight}")
    rows = [(a, c, b, dep, arr, r["full_market"] == "yes")]
    if "1" in r["commercial_legs"]:
        rows.append((a, b, None, dep, first, False))
    if "2" in r["commercial_legs"]:
        rows.append((b, c, None, second, arr, False))
    for origin, dest, stop, local_dep, local_arr, _ in rows:
        if (origin, dest) in {("MEL", "CBR"), ("CBR", "MEL")} and carrier == "QR":
            raise ValueError("No domestic sale on Qatar Airways")
    return rows


def build() -> dict:
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    data = {}
    used = set()
    calendar = defaultdict(set)
    with (HERE / "services.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            ids = row["sources"].split("|") + ["gov"]
            if not set(ids) <= sources.keys() or len(ids) < 3:
                raise ValueError(f"Check sources for {row['number']}")
            used.update(ids)
            for a, b, via, dep, arr, complete in expand(row):
                record = data.setdefault(
                    (a, b),
                    {
                        "from": a,
                        "to": b,
                        "complete": complete,
                        "sources": [],
                        "flights": {},
                    },
                )
                if complete != record["complete"]:
                    raise ValueError(f"Inconsistent completeness on {a}-{b}")
                record["sources"] = list(dict.fromkeys(record["sources"] + ids))
                days = shift(row["days"], dep[1])
                number = row["number"]
                key = (a, b, number)
                if calendar[key].intersection(days):
                    raise ValueError(f"Duplicate flights on {key}")
                calendar[key].update(days)
                kind = (number, dep[0], arr[0], arr[1] - dep[1], row["type"], via)
                f = record["flights"].setdefault(
                    kind,
                    {
                        "airline": number[:2],
                        "number": number,
                        "days": "",
                        "type": row["type"],
                        "departs": dep[0],
                        "arrives": arr[0],
                        "arrivalDay": arr[1] - dep[1],
                        "sources": ids,
                    },
                )
                f["days"] = "".join(sorted(f["days"] + days))
                if via:
                    f["via"] = [via]
    routes = []
    for _, record in sorted(data.items()):
        record["flights"] = sorted(
            record["flights"].values(), key=lambda x: (x["departs"], x["number"])
        )
        routes.append(record)
    if sources.keys() != used:
        raise ValueError("Remove unused sources")
    return {"week": WEEK, "sources": sources, "routes": routes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = build()
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if DEST.read_text(encoding="utf-8") != text:
            raise SystemExit("Stale through-service data")
    else:
        DEST.parent.mkdir(parents=True, exist_ok=True)
        DEST.write_text(text, encoding="utf-8", newline="\n")
    routes = result["routes"]
    through = sum(len(f["days"]) for r in routes for f in r["flights"] if "via" in f)
    segments = sum(
        len(f["days"]) for r in routes for f in r["flights"] if "via" not in f
    )
    print(
        f"{len(routes)} directional pairs, {through} through journeys, {segments} bookable segment instances"
    )


if __name__ == "__main__":
    main()
