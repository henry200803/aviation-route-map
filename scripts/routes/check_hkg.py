"""Check HKG through services against historical HKIA passenger movements."""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data/verified/hkg-through/schedules.json"
API = "https://www.hongkongairport.com/flightinfo-rest/rest/flights/past"
OPERATORS = {"CX": "CPA", "TV": "TBA", "EK": "UAE"}


def read_hkia(day: date, arriving: bool, folder: Path | None) -> set[tuple]:
    mode = str(arriving).lower()
    if folder:
        raw = (folder / f"{day}-{mode}.json").read_bytes()
    else:
        query = urlencode({"date": day, "lang": "en", "cargo": "false", "arrival": mode})
        request = Request(f"{API}?{query}", headers={
            "User-Agent": "AirAtlas/1.0 (public data timetable verification)",
            "Accept": "application/json",
        })
        with urlopen(request, timeout=30) as response:
            raw = response.read()
    movements = set()
    for block in json.loads(raw):
        # A delayed service can appear in the previous day's section.
        if block["date"] != day.isoformat():
            continue
        if block["cargo"] or block["arrival"] != arriving:
            raise ValueError(f"Unexpected HKIA feed for {day}")
        for row in block["list"]:
            points = row["origin" if arriving else "destination"]
            if len(points) <= 1:
                continue
            operator = row["flight"][0]
            movements.add((
                operator["no"].replace(" ", ""), operator["airline"], tuple(points), row["time"]
            ))
    return movements


def check(folder: Path | None) -> int:
    data = json.loads(FILE.read_text(encoding="utf-8"))
    week = date.fromisoformat(data["week"])
    if week != date(2026, 12, 14):
        raise ValueError("Review the historical evidence window for the new week")
    checked = 0
    # On 18 December the archive ran through 17 December. The preceding
    # Friday-Sunday corroborate the pattern, not later operations that week.
    for offset in range(-3, 4):
        day = week + timedelta(days=offset)
        for arriving in (False, True):
            found = read_hkia(day, arriving, folder)
            for route in data["routes"]:
                if (route["to"] == "HKG") != arriving:
                    continue
                for f in route["flights"]:
                    local_day = day - timedelta(days=f["arrivalDay"] if arriving else 0)
                    if str(local_day.isoweekday()) not in f["days"]:
                        continue
                    path = [route["from"], *f["via"], route["to"]]
                    expected = (
                        f["number"], OPERATORS[f["airline"]],
                        tuple(path[:-1] if arriving else path[1:]),
                        f["arrives" if arriving else "departs"],
                    )
                    if expected not in found:
                        raise ValueError(f"Review {day} {expected}")
                    checked += 1
    return checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--fetch", action="store_true", help="Query DATA.GOV.HK's airport API")
    inputs.add_argument("--source-dir", type=Path, help="Read previously downloaded JSONs")
    args = parser.parse_args()
    print(f"Matched {check(args.source_dir)} dated HKIA passenger records")
