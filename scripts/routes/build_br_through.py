"""Rebuild reviewed same-number passenger services via Brazil from ANAC filings."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfoNotFoundError

from scripts.anac.build import BASE, ROOT, WEEK, Leg, iter_legs


EVIDENCE = Path(__file__).with_name("br_markets.json")
OUTPUT = ROOT / "data/verified/br-through/schedules.json"


def patterns(legs: list[Leg], path: tuple[str, str, str]) -> list[list]:
    origin, stop, dest = path
    groups = defaultdict(list)
    seen = set()
    for first in legs:
        if first.sequence != 1 or (first.origin, first.dest) != (origin, stop):
            continue
        day = (first.departure.date() - WEEK).days + 1
        if not 1 <= day <= 7:
            continue
        # Some flights serve just the initial leg on particular weekdays.
        # The same number on an adjacent UTC day is not proof of a through flight.
        matches = [
            second for second in legs
            if second.sequence == 2
            and (second.origin, second.dest) == (stop, dest)
            and first.reference == second.reference
            and first.operator == second.operator
            and first.raw_number == second.raw_number
            and first.number == second.number
            and first.equipment == second.equipment
            and timedelta(minutes=15) <= second.departure - first.arrival <= timedelta(hours=5)
        ]
        if not matches:
            continue
        if len(matches) != 1 or day in seen:
            raise ValueError(f"Ambiguous continuation for {first.number} on weekday {day}")
        seen.add(day)
        last = matches[0]
        key = (
            first.equipment, first.departure.strftime("%H:%M"), last.arrival.strftime("%H:%M"),
            (last.arrival.date() - first.departure.date()).days,
        )
        groups[key].append(str(day))
    if not groups:
        raise ValueError(f"No continuous filings for {path}")
    return [[*key, "".join(sorted(days))] for key, days in sorted(groups.items())]


def build() -> dict:
    reviewed = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    if reviewed["week"] != WEEK.isoformat():
        raise ValueError("Recheck market evidence before changing week")
    by_number = defaultdict(list)
    for leg in iter_legs():
        by_number[leg.number].append(leg)
    sources = {"siros": {
        "title": f"ANAC · SIROS · {WEEK}",
        "url": f"{BASE}/voos/serie/{WEEK.year}/",
    }}
    routes = []
    exceptions = reviewed["exceptions"].copy()
    # Only join journeys for which a through fare or operator announcement
    # and a published timetable were independently checked.
    for market in reviewed["markets"]:
        a, stop, b = market["path"].split("-")
        key = market["path"].lower()
        sources[key] = {"title": market["title"], "url": market["url"]}
        for number, (origin, dest) in zip(market["flights"], [(a, b), (b, a)], strict=True):
            timetable = "check-" + number
            sources[timetable] = {
                "title": f"FlyTeam · {number} · {WEEK:%Y-%m}",
                "url": "https://flyteam.jp/en/flightnumber/" + number,
            }
            refs = ["siros", key, timetable]
            legs = by_number[number]
            if {leg.airline for leg in legs} != {number[:2]}:
                raise ValueError(f"Review operator of {number}")
            rows = patterns(legs, (origin, stop, dest))
            correction = exceptions.pop(number, None)
            if correction:
                if rows != [correction["filed"]]:
                    raise ValueError(f"Review changed filing for {number}")
                rows = [correction["reviewed"]]
                ref = "review-" + number
                refs.append(ref)
                sources[ref] = {"title": correction["title"], "url": correction["url"]}
            routes.append({
                "from": origin, "to": dest, "complete": False, "sources": refs,
                "flights": [{
                    "airline": number[:2], "number": number, "via": [stop],
                    "days": days, "type": model, "departs": dep, "arrives": arr,
                    "arrivalDay": shift,
                } for model, dep, arr, shift, days in rows],
            })
    if exceptions:
        raise ValueError(f"Unused schedule corrections: {list(exceptions)}")
    return {"week": WEEK.isoformat(), "sources": sources, "routes": routes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare to the saved JSON")
    args = parser.parse_args()
    try:
        data = build()
    except ZoneInfoNotFoundError as exc:
        parser.error(f"{exc}. Install tzdata if your system lacks IANA time zones.")
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            parser.error("Through timetable differs. Review before rebuilding.")
    else:
        OUTPUT.parent.mkdir(exist_ok=True, parents=True)
        OUTPUT.write_bytes(text.encode())
    count = sum(len(f["days"]) for r in data["routes"] for f in r["flights"])
    print(f"{WEEK} | {len(data['routes'])} through markets | {count} dated journeys")


if __name__ == "__main__":
    main()
