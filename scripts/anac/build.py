"""Build scheduled passenger legs touching Brazil, with departure-local weekdays."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

if __package__:
    from .snapshot import ARCHIVE, BASE, HERE, MANIFEST, SERVICE_TYPES, WEEK
else:
    from snapshot import ARCHIVE, BASE, HERE, MANIFEST, SERVICE_TYPES, WEEK

ROOT = HERE.parents[1]
CATALOG = ROOT / "public/data/airports.json"
OUTPUT = ROOT / "data/verified/br/schedules.json"
TIMESTAMP = "%d/%m/%Y %H:%M:%S"

# SIROS identifies the registered operator. Some airline groups publish their
# schedules under one shared prefix. Keep both notions separate in Flight.
MARKETED_AS = {
    "ACN": "AD", "TAM": "LA", "LAP": "LA", "LPE": "LA", "ARE": "LA",
    "JES": "JA", "SKX": "H2",
}


@dataclass(frozen=True)
class Leg:
    reference: date
    sequence: int
    operator: str
    raw_number: str
    airline: str
    number: str
    origin: str
    dest: str
    departure: datetime
    arrival: datetime
    equipment: str
    domestic: bool


def catalog() -> dict[str, dict]:
    return {a["iata"]: a for a in json.loads(CATALOG.read_text(encoding="utf-8"))}


def codes(archive: ZipFile, name: str) -> dict[str, str]:
    rows = csv.DictReader(io.StringIO(archive.read(name).decode("utf-8")), strict=True)
    return {r["icao"]: r["iata"] for r in rows}


def apply_corrections(occurrences: dict, sources: dict) -> None:
    """Apply only reviewed changes whose date, endpoints and original values match."""
    corrections = json.loads((HERE / "corrections.json").read_text(encoding="utf-8"))
    if corrections["week"] != WEEK.isoformat():
        raise ValueError("Review the dated ANAC corrections before publishing a new week")
    sources.update(corrections["sources"])
    seen = set()
    for change in corrections["changes"]:
        *flight, mask = change["key"]
        refs = tuple(change["sources"])
        if not refs or any(key not in sources for key in refs) or not re.fullmatch("[1-7]+", mask):
            raise ValueError(f"Invalid dates or evidence for {flight}")
        for day in mask:
            key = (*flight, day)
            old, new = occurrences.get(key), change["replacement"]
            if key in seen or change["previous"] != (list(old[:4]) if old else None):
                raise ValueError(f"Review dated correction {key}")
            seen.add(key)
            if new is None:
                del occurrences[key]
            else:
                occurrences[key] = (*new, refs)


def iter_legs(airports=None):
    """All passenger filings, including the boundary dates and intermediate stops."""
    if airports is None:
        airports = catalog()
    counts = Counter()
    with ZipFile(ARCHIVE) as archive:
        operators = codes(archive, "operators.csv")
        iatas = codes(archive, "airports.csv")
        zones = {code: ZoneInfo(airports[code]["tz"]) for code in iatas.values()}
        # These local-time rules changed in tzdata 2026.6. Pin the offsets
        # for this release's service week so host tzdb versions cannot move a
        # departure by an hour. See docs/schedules-br.md for cross-checks.
        if WEEK == date(2026, 12, 14):
            zones["CMN"] = timezone.utc
            zones["YYC"] = timezone(timedelta(hours=-6))
        with archive.open("voos.csv") as handle:
            reader = csv.reader(io.TextIOWrapper(handle, encoding="utf-8"), delimiter=";", strict=True)
            next(reader)
            for row in reader:
                ref, op, _, seq, num, equip, seats, dep, utc_dep, arr, utc_arr, service = row
                reference = datetime.strptime(ref, TIMESTAMP).date()
                counts[reference.isoformat()] += 1
                if service not in SERVICE_TYPES:
                    continue
                origin, dest = iatas[dep], iatas[arr]
                # The prefix Z is SIROS's uniqueness marker on a UTC reporting
                # date. It is not part of the public flight number.
                if not re.fullmatch(r"Z?[0-9]{4}", num) or not int(seats):
                    raise ValueError(f"Review passenger record {reader.line_num}")
                filed = operators[op]
                carrier = op if op == "ABJ" else filed  # E4 is shared by unrelated airlines.
                number = MARKETED_AS.get(op, carrier) + str(int(num.removeprefix("Z")))
                departure = datetime.strptime(utc_dep, TIMESTAMP).replace(tzinfo=timezone.utc)
                arrival = datetime.strptime(utc_arr, TIMESTAMP).replace(tzinfo=timezone.utc)
                if origin == dest or not timedelta() < arrival - departure < timedelta(days=1):
                    raise ValueError(f"Review times for {op} {num} on {reference}")
                yield Leg(
                    reference, int(seq), op, num, carrier, number, origin, dest,
                    departure.astimezone(zones[origin]), arrival.astimezone(zones[dest]),
                    equip, service.endswith("DOMÉSTICA"),
                )
    expected = {k: v for entry in MANIFEST["archives"] for k, v in entry["referenceRows"].items()}
    if counts != expected:
        raise ValueError("Missing or repeated UTC reference days")


def build() -> dict:
    airports = catalog()
    sources = {
        "siros": {
            "title": f'ANAC · SIROS · {MANIFEST["archives"][0]["date"]} – {MANIFEST["archives"][-1]["date"]}',
            "url": f"{BASE}/voos/serie/{WEEK.year}/",
        },
    }
    # Key by local operating day before compressing weekly patterns.
    occurrences = {}
    for leg in iter_legs(airports):
        day = (leg.departure.date() - WEEK).days + 1
        if not 1 <= day <= 7:
            continue
        brazil = sum(airports[k]["country"] == "BR" for k in (leg.origin, leg.dest))
        # Remove unrelated foreign sectors and domestic technical legs of
        # international services which lack evidence of stand-alone sales.
        if not brazil or (brazil == 2 and not leg.domestic):
            continue
        if leg.domestic and brazil != 2:
            raise ValueError(f"Review domestic endpoints for {leg}")
        key = (leg.origin, leg.dest, leg.airline, leg.number, str(day))
        value = (
            leg.equipment, leg.departure.strftime("%H:%M"), leg.arrival.strftime("%H:%M"),
            (leg.arrival.date() - leg.departure.date()).days, ("siros",),
        )
        if key in occurrences:
            raise ValueError(f"Duplicate departure {key}")
        occurrences[key] = value

    apply_corrections(occurrences, sources)

    patterns = defaultdict(lambda: defaultdict(dict))
    for (origin, dest, carrier, number, day), (equipment, dep, arr, shift, ref) in occurrences.items():
        patterns[origin, dest][dep, number, carrier, equipment, arr, shift][day] = ref
    routes = []
    for (origin, dest), variants in sorted(patterns.items()):
        flights = []
        for (dep, number, carrier, equipment, arr, shift), evidence in sorted(variants.items()):
            flight = {
                "airline": carrier, "number": number, "days": "".join(sorted(evidence)),
                "type": equipment, "departs": dep, "arrives": arr, "arrivalDay": shift,
            }
            if equipment == "A330":
                # The family is known. No specific ICAO variant was filed.
                flight.update(type="", body="wide")
            refs = sorted({id_ for day_refs in evidence.values() for id_ in day_refs})
            if refs != ["siros"]:
                flight["sources"] = refs
            flights.append(flight)
        routes.append({
            "from": origin, "to": dest,
            "complete": all(airports[code]["country"] == "BR" for code in (origin, dest)),
            "sources": ["siros"], "flights": flights,
        })
    return {"week": WEEK.isoformat(), "sources": sources, "routes": routes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the committed schedule offline")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        data = build()
    except ZoneInfoNotFoundError as exc:
        parser.error(f"{exc}. Install the tzdata Python package if your OS lacks IANA time zones.")
    content = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.check:
        if args.output.read_text(encoding="utf-8") != content:
            parser.error(f"{args.output} differs from the official extract and dated corrections")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(content.encode())
    routes = data["routes"]
    count = sum(len(f["days"]) for r in routes for f in r["flights"])
    print(f"{WEEK}: {len(routes):,} directed routes, {count:,} scheduled departures")


if __name__ == "__main__":
    main()
