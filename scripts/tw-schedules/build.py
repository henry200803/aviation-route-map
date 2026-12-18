"""Reproduce a dated, reviewed passenger timetable from CAA open data.

Run from any directory. No dependencies or network requests are necessary.
The source editions, service exceptions and equipment changes apply to this
particular week only. See docs/schedules-tw.md for the refresh procedure.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source"
OUTPUT = HERE.parents[1] / "data/verified/tw/schedules.json"
WEEK = date(2026, 12, 14)
HASHES = {
    "6066": "b12741757bb74b533a510ec72db75ec73f9e17a0f86de511cbf6ac47cda08575",
    "9973": "6f71960991c84dee51d0624d9e5bbb00551e7fdf9e9110959a93d7bc5f486017",
}
ORIGINS = frozenset("CMJ CYI GNI HUN KHH KNH KYD LZN MFK MZG RMQ TNN TSA TTT WOT".split())
ALL_DAYS = "1234567"

# Only equipment that appears in these two CAA releases is translated.
# AT7 and 73K are operator- and edition-specific, not universal mappings.
AIRCRAFT = {
    "223": "BCS3", "320": "A320", "321": "A321", "32N": "A20N", "32Q": "A21N",
    "333": "A333", "738": "B738", "73J": "B739", "77W": "B77W",
    "781": "B78X", "788": "B788", "789": "B789", "7M8": "B38M",
    "DHT": "DHC6", "ATR72-600": "AT76",
}

# The monthly feed also contains recurring supplementary rotations. These
# exceptions use the airport's local departure weekdays and only apply to
# the selected week. See the dated airport notices linked in the notes.
EXCLUDE = {
    # Explicit passenger charter
    "VJ5981": ALL_DAYS, "JX306": ALL_DAYS,
    # Kinmen airport
    "B78911": "234", "B78912": "234", "AE301": "23", "AE302": "23",
    "B78951": "234", "B78952": "234", "AE765": "23", "AE766": "23",
    "AE1261": "237", "AE1262": "237", "B78829": "234", "B78830": "234",
    "AE1277": "14", "AE1278": "14", "B78985": "3", "B78986": "3",
    # Penghu airport
    "B78627": "6", "B78628": "6", "B79109": "13", "B79110": "13",
    "B78689": "7", "B78690": "7", "AE331": "367", "AE332": "367",
    "B78691": "136", "B78692": "136", "B78635": "23", "B78636": "23",
    "AE791": "23", "AE792": "23", "B78681": "3", "B78680": "3",
    # Extra or inconclusive status, do not count these as regular service.
    "AE305": ALL_DAYS, "AE306": ALL_DAYS, "AE337": ALL_DAYS, "AE338": ALL_DAYS,
    "B79195": ALL_DAYS, "B79196": ALL_DAYS,
}

# Several overlapping A rows describe the same flight. Keep the departure
# time matched by the public schedule for this week, never both copies.
DISAMBIGUATE = {
    "AE303": "10:20", "AE332": "09:05", "AE361": "06:35", "AE362": "08:10",
    "AE365": "08:15", "AE366": "09:45", "AE763": "10:15", "AE781": "07:40",
    "AE782": "09:00",
}

# Specific equipment and time changes validated against the date-level
# published passenger timetable. The CAA form lists a primary type and
# multiple authorised substitutes without assigning them to dates.
CORRECTIONS = {
    "FM852": [(ALL_DAYS, {"arrives": "13:20"})],
    "FM802": [("1357", {"arrives": "13:55"}), ("246", {"arrives": "14:15"})],
    "FM820": [("16", {"arrives": "16:00"})],
    "3U8392": [(ALL_DAYS, {"type": "A20N"})],
    "HO1312": [("37", {"type": "A21N"}), ("6", {"type": "A20N"})],
    "CI583": [("7", {"type": "B738"})],
    "AE763": [("345", {"departs": "10:45", "arrives": "11:50"})],
    "AE791": [("45", {"departs": "17:00", "arrives": "17:45"})],
    "AE792": [("45", {"departs": "18:30", "arrives": "19:10"})],
}

SOURCES = {
    "6066": ("民用航空局 2026 · 國內定期航線月份班表", "https://data.gov.tw/dataset/6066"),
    "9973": ("民用航空局 2026 · 國際及兩岸定期班表", "https://data.gov.tw/dataset/9973"),
    "license": ("Open Government Data License 1.0", "https://data.gov.tw/license"),
    "MZG": ("澎湖機場 · 2026/12", "https://www.mkport.gov.tw/UploadFile/20261109155525.pdf"),
    "KHH": ("高雄國際航空站 · 定期班表", "https://www.kia.gov.tw/FLIPLAN.html"),
    "TPE-PVG": ("Taipei Taoyuan → Pudong · 2026/12", "https://flyteam.jp/en/airline_route/tpe_pvg/flight_schedule/2026/12"),
    "PVG-week": ("Direct Flights · TPE → PVG", "https://www.directflights.com/TPE-PVG"),
    "PVG-check": ("TPE → PVG · 2026/12/18", "https://www.airportia.com/route/taipei-shanghai-flights-tpe-pvg/"),
    "B7": ("EVA Air · B7 operation", "https://www.flightstats.com/v2/flight-details/B7/502"),
    "AE": ("China Airlines · AE operation", "https://www.flightstats.com/v2/flight-tracker/AE/1857"),
    "AE791": ("AE791 · 2026/12", "https://flyteam.jp/flightnumber/AE791"),
    "AE792": ("AE792 · 2026/12", "https://flyteam.jp/flightnumber/AE792"),
}
for pair in ("TSA-SHA", "TSA-PVG", "KHH-PVG", "TSA-CTU", "RMQ-KNH", "TSA-MZG"):
    slug = pair.lower().replace("-", "_")
    SOURCES[pair] = (f"{pair} · 2026/12", f"https://flyteam.jp/en/airline_route/{slug}/flight_schedule/2026/12")
for number, pair in enumerate(("TNN-KNH", "KNH-TNN", "CYI-KNH", "KNH-CYI", "RMQ-KNH",
                               "KNH-RMQ", "KHH-KNH", "KNH-KHH", "TSA-KNH", "KNH-TSA"), 7):
    SOURCES[f"KNH{number}"] = (f"金門航空站 · {pair}", f"https://www.kma.gov.tw/FlyInfo/FixedDetails.aspx?id={number}&menuid=7")


def operating_days(row: dict[str, str]) -> str:
    first = datetime.strptime(row["ScheduleStartDate"], "%Y/%m/%d").date()
    last = datetime.strptime(row["ScheduleEndDate"], "%Y/%m/%d").date()
    mask = row["WeekDay"]
    if not re.fullmatch(r"[01][02][03][04][05][06][07]", mask) or first > last:
        raise ValueError(f"Invalid service calendar {first} {last} {mask}")
    return "".join(
        day for index, day in enumerate(mask)
        if day != "0" and first <= WEEK + timedelta(days=index) <= last
    )


def identity(row: dict[str, str]) -> tuple[str, str]:
    carrier = row["Airline"]
    airframe = row["AircraftType"]
    if airframe == "AT7" and carrier in {"AE", "B7"}:
        return carrier, "AT76"
    if carrier == "B7" and airframe == "321":
        return "BR", "A321"
    if carrier == "AE" and airframe in {"73K", "738", "32Q"}:
        return "CI", "A21N" if airframe == "32Q" else "B738"
    return carrier, AIRCRAFT.get(airframe, "")


def clock(value: str) -> str:
    if not re.fullmatch(r"(?:[01]\d|2[0-3])[0-5]\d", value):
        raise ValueError(f"Expected local HHMM, received {value!r}")
    return f"{value[:2]}:{value[2:]}"


def read_rows(name: str):
    with zipfile.ZipFile(SOURCE / "caa-2026-12.zip") as archive:
        data = archive.read(f"{name}.csv")
    if hashlib.sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"Source {name} changed. Review this edition's calendar and exceptions.")
    yield from csv.DictReader(io.StringIO(data.decode("utf-8-sig")))


def collect(name: str, rows, stats: Counter):
    active = defaultdict(list)
    withdrawn = set()
    marketing = set()
    for row in rows:
        origin, destination = row["DepartureAirport"], row["ArrivalAirport"]
        if origin not in ORIGINS:
            continue
        days = operating_days(row)
        if not days:
            continue
        if name == "6066" and (destination not in ORIGINS or row["Airline"] not in {"B7", "AE", "DA"}):
            raise ValueError("Unexpected domestic service in this edition")
        if any(row[f"TransitAirport_{n}"] for n in range(1, 6)):
            continue
        flight = row["FlightNumber"]
        if not flight.startswith(row["Airline"]) or row["Flag"] not in ("A", "X"):
            raise ValueError(f"Unexpected flight identifier or flag for {flight}")
        for day in days:
            key = origin, destination, flight, day
            if row["Flag"] == "X":
                withdrawn.add(key)
                continue
            active[key].append(row)
            for share in row["CodeShareInfo"].split(";"):
                if share.strip():
                    marketing.add((origin, destination, share.strip(), day))
    for key, options in sorted(active.items()):
        origin, destination, number, day = key
        stats["overlaps"] += len(options) - 1
        if key in withdrawn:
            stats["withdrawn"] += 1
            continue
        if key in marketing:
            stats["marketing"] += 1
            continue
        if day in EXCLUDE.get(number, ""):
            stats["excluded"] += 1
            continue
        if len(options) > 1:
            options = [r for r in options if clock(r["DepartureDateTime"]) == DISAMBIGUATE.get(number)]
        if len(options) != 1:
            raise ValueError(f"Unresolved overlap {key}")
        row = options[0]
        carrier, equipment = identity(row)
        values = {
            "airline": carrier, "number": number, "type": equipment,
            "departs": clock(row["DepartureDateTime"]), "arrives": clock(row["ArrivalDateTime"]),
        }
        for mask, changes in CORRECTIONS.get(number, []):
            if day in mask:
                values.update(changes)
        # All routes in these two snapshots are intra-regional daytime
        # flights. Do not extrapolate this for night or intercontinental flights.
        if values["arrives"] <= values["departs"]:
            raise ValueError(f"Arrival date requires manual review {key}")
        stats[name] += 1
        yield origin, destination, day, values


def sources_for(origin: str, destination: str, flights: list[dict]) -> list[str]:
    if origin == "TPE":
        return ["TPE-PVG", "PVG-week", "PVG-check"]
    sources = ["6066" if destination in ORIGINS else "9973", "license"]
    pair = f"{origin}-{destination}"
    if pair in SOURCES:
        sources.append(pair)
    for source in ("MZG", "KHH"):
        if source in (origin, destination):
            sources.append(source)
    for key, (title, _) in SOURCES.items():
        if key.startswith("KNH") and title.endswith(pair):
            sources.append(key)
    for ref in ("AE791", "AE792"):
        if any(f["number"] == ref for f in flights):
            sources.append(ref)
    for ref in ("B7", "AE"):
        if any(f["number"].startswith(ref) and f["airline"] != ref for f in flights):
            sources.append(ref)
    return sources


def build():
    by_route = defaultdict(lambda: defaultdict(set))
    stats = Counter()
    seen = set()

    def add(origin, dest, day, item):
        uid = origin, dest, day, item["number"]
        if uid in seen:
            raise ValueError(f"Duplicate flight {uid}")
        seen.add(uid)
        by_route[origin, dest][tuple(sorted(item.items()))].add(day)

    for ident in sorted(HASHES):
        for origin, dest, day, flight in collect(ident, read_rows(ident), stats):
            add(origin, dest, day, flight)
    with (SOURCE / "tpe-pvg-2026-12-14.csv").open(encoding="utf8", newline="") as file:
        for flight in csv.DictReader(file):
            days = flight.pop("days")
            flight["airline"] = flight["number"][:2]
            for day in days:
                add("TPE", "PVG", day, flight)
                stats["TPE"] += 1

    routes = []
    for (origin, dest), entries in sorted(by_route.items()):
        flights = [
            {**dict(item), "arrivalDay": 0, "days": "".join(sorted(days))}
            for item, days in entries.items()
        ]
        flights.sort(key=lambda item: (item["departs"], item["number"], item["days"]))
        # The domestic file interleaves extra and regular services. It is
        # deliberately a lower bound, even after filtering announced extras.
        routes.append({
            "from": origin, "to": dest, "complete": dest not in ORIGINS,
            "sources": sources_for(origin, dest, flights), "flights": flights,
        })

    used = {key for route in routes for key in route["sources"]}
    sources = {key: {"title": SOURCES[key][0], "url": SOURCES[key][1]} for key in sorted(used)}
    return {"week": WEEK.isoformat(), "sources": sources, "routes": routes}, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the committed JSON")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    payload, stats = build()
    if args.check:
        if payload != json.loads(args.output.read_text(encoding="utf8")):
            raise SystemExit("Schedule differs from the reviewed source snapshot")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
    print(f"{len(payload['routes'])} directed routes, {dict(stats)}")


if __name__ == "__main__":
    main()
