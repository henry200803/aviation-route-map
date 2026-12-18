"""Convert a local, licensed OAG WDF CSV to one week of scheduled flights.

Only Python 3.11+ is required. No network requests. See docs/wdf.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

# Public WDF layout, 2026-10-23. One-based positions apply ONLY to --headerless.
LAYOUT = {
    "carrier": (1, "Carrier Code"),
    "service": (3, "Service Number"),
    "suffix": (4, "Operational Suffix"),
    "origin": (5, "Departure Port Code"),
    "destination": (10, "Arrival Port Code"),
    "departs": (15, "Departure Time"),
    "arrives": (16, "Arrival Time"),
    "offset": (17, "Arrival Day"),
    "days": (19, "Days Of Operation"),
    "start": (20, "Effective From Date"),
    "end": (21, "Effective To Date"),
    "stops": (22, "Stops"),
    "aircraft": (25, "Specific Equipment Type ICAO"),
    "change": (26, "Equipment Change"),
    "kind": (27, "Service Type"),
    "dei": (38, "Comment 010/050"),
    "marker": (39, "Operating/Non-Operating Marker"),
    "ghost": (40, "Ghost Flight"),
    "duplicates": (41, "Duplicate Services"),
    "operator": (42, "Shared Airline Designator Code"),
    "operator_name": (43, "Shared Airline Designator Name"),
    "restriction": (45, "Restriction"),
    "routing": (47, "Full Routing"),
    "intermediate": (49, "Intermediate Ports"),
    "approval": (51, "Government Approval"),
}
LAYOUT_URL = "https://knowledge.oag.com/docs/wdf-record-layout"
DAY_OFFSETS = {"P": -1, "0": 0, "1": 1, "2": 2}


def column_indices(header: list[str] | None, include_through: bool) -> dict[str, int]:
    if header is None:
        return {key: position - 1 for key, (position, _) in LAYOUT.items()}

    def normalize(value: str) -> str:
        return re.sub(r"[^a-z0-9]", "", value.lower())

    labels = [normalize(label) for label in header]
    indices = {}
    for key, (_, label) in LAYOUT.items():
        if not include_through and key in {"routing", "change"}:
            continue
        name = normalize(label)
        if key == "operator_name" and name not in labels:
            continue
        if labels.count(name) != 1:
            raise ValueError(f"Expected exactly one WDF column named {label!r}")
        indices[key] = labels.index(name)
    return indices


def service_date(value: str) -> date:
    if not re.fullmatch(r"[0-9]{8}", value):
        raise ValueError("Expected a WDF date in YYYYMMDD format")
    return date.fromisoformat(value)


def local_time(value: str) -> str:
    if not value:
        return ""
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3])[0-5][0-9]", value):
        raise ValueError("Expected a local time in HHMM format")
    return f"{value[:2]}:{value[2:]}"


def local_days(value: str, week: tuple[date, ...], start: date, end: date) -> str:
    # WDF recurrence is on the local *departure* calendar. Never shift to UTC.
    digits = re.sub(r"[ .-]", "", value)
    if not re.fullmatch(r"[1-7]+", digits) or digits != "".join(sorted(set(digits))):
        raise ValueError("Expected ordered, unique departure weekdays 1–7")
    return "".join(d for d in digits if start <= week[int(d) - 1] <= end)


def permits_local_passengers(value: str) -> bool:
    if not value:
        return True
    if not re.fullmatch(r"[ABCDEFGHIKMNOQTVWXY][PCM]*", value):
        raise ValueError("Unrecognized WDF traffic restriction")
    # A trailing scope can limit a restriction to cargo or mail only.
    return value[0] in "BCF" or (len(value) > 1 and "P" not in value[1:])


@dataclass(frozen=True, slots=True)
class ServicePolicy:
    """Service type and traffic rights must change together for future feeds."""

    service_types: frozenset[str]
    permits_traffic: Callable[[str], bool]


# The CLI exposes only the scheduled-passenger policy. Other feeds must use
# their own policy and be kept in separate datasets.
PASSENGERS = ServicePolicy(frozenset({"J", "S"}), permits_local_passengers)


def through_stops(
    origin: str, destination: str, count: int, intermediate: str, full: str
) -> tuple[str, ...]:
    """Validate a filed through service. Never construct one by joining legs."""
    if count > 13 or len(intermediate) != 3 * count or not re.fullmatch(r"[A-Z]+", intermediate):
        raise ValueError("Intermediate Ports must specify every filed stop, up to 13")
    if not re.fullmatch(r"(?:[A-Z]{3}){3,}", full):
        raise ValueError("Through service requires the complete Full Routing")
    via = tuple(re.findall(r"[A-Z]{3}", intermediate))
    path = (origin, *via, destination)
    if len(set(path)) != len(path):
        raise ValueError("Through service has ambiguous repeated airports")
    # A through service can cover a subsection of a longer routing. A full
    # routing also appears on the separate nonstop rows, so it cannot alone
    # prove that the longer through service is filed.
    entire = tuple(re.findall(r"[A-Z]{3}", full))
    if not any(entire[i : i + len(path)] == path for i in range(len(entire) - len(path) + 1)):
        raise ValueError("Through service disagrees with Full Routing")
    return via


def iata(code: str, carrier_map: dict[str, str]) -> str:
    mapped = carrier_map.get(code, code)
    if not re.fullmatch(r"[A-Z0-9]{2}", mapped) or mapped.isdigit():
        raise ValueError("Unresolved carrier designator. Supply a verified --carrier-map")
    return mapped


def duplicate_numbers(value: str) -> set[str]:
    """Use explicit IATA flight references only. Never create flights from them."""
    matches = re.findall(r"\b([A-Z0-9]{2}) *([0-9]{1,4})([A-Z]?)\b", value)
    return {f"{prefix}{int(number)}{suffix}" for prefix, number, suffix in matches}


@dataclass(frozen=True, slots=True)
class Flight:
    airline: str
    number: str
    aircraft: str
    departs: str
    arrives: str
    offset: int | None
    via: tuple[str, ...] = ()

    def as_json(self, days: str) -> dict:
        flight = {
            "airline": self.airline,
            "number": self.number,
            "days": days,
            "type": self.aircraft,
        }
        if self.departs:
            flight["departs"] = self.departs
        if self.arrives:
            flight["arrives"] = self.arrives
        if self.offset is not None:
            flight["arrivalDay"] = self.offset
        if self.via:
            flight["via"] = list(self.via)
        return flight


@dataclass(slots=True)
class Record:
    """Look up fields lazily so that out-of-scope rows stay inexpensive."""

    values: list[str]
    indices: dict[str, int]

    def __getitem__(self, key: str) -> str:
        return self.values[self.indices[key]].strip().upper()

    def exclusion(self, include_through: bool, policy: ServicePolicy) -> str | None:
        if not self["kind"]:
            raise ValueError("Missing Service Type")
        if self["kind"] not in policy.service_types:
            return "other_services"
        if not re.fullmatch(r"[0-9]+", self["stops"]):
            raise ValueError("Invalid stop count")
        stops = int(self["stops"])
        if not include_through and stops:
            return "stopping"
        marker, dei = self["marker"], self["dei"]
        if marker == "N" or dei == "050" or (stops and dei in {"015", "055"}):
            return "marketing"
        if self["ghost"] or self["approval"]:
            return "ghost_or_pending"
        if stops and self["change"]:
            return "equipment_change"
        if marker not in {"", "O"} or (dei not in {"", "010"} and not (stops and dei == "011")):
            raise ValueError("Unrecognized operating marker or DEI")
        if not policy.permits_traffic(self["restriction"]):
            return "restricted"
        return None

    def operating_days(self, week: tuple[date, ...]) -> str:
        start, end = service_date(self["start"]), service_date(self["end"])
        if end == date(2038, 1, 1):  # WDF open-ended sentinel
            end = date.max
        if end < start:
            raise ValueError("Effective To Date precedes Effective From Date")
        if end < week[0] or start > week[-1]:
            return ""
        return local_days(self["days"], week, start, end)

    def flight(self, carrier_map: dict[str, str]) -> Flight:
        stops = int(self["stops"])
        via = ()
        if stops:
            via = through_stops(
                self["origin"], self["destination"], stops, self["intermediate"], self["routing"]
            )
        elif self["intermediate"]:
            raise ValueError("A nonstop record cannot have Intermediate Ports")

        carrier = iata(self["carrier"], carrier_map)
        if not self["operator"] and "operator_name" in self.indices and self["operator_name"]:
            raise ValueError("Disclosed operating airline has no designator")
        operator = iata(self["operator"], carrier_map) if self["operator"] else carrier
        service, suffix = self["service"], self["suffix"]
        if not re.fullmatch(r"[0-9]{1,4}", service) or not int(service):
            raise ValueError("Expected a service number from 1 to 9999")
        if not re.fullmatch(r"[A-Z]?", suffix):
            raise ValueError("Expected a single-letter operational suffix or blank")
        number = f"{carrier}{int(service)}{suffix}"
        aircraft = self["aircraft"]
        if aircraft and not re.fullmatch(r"[A-Z0-9]{2,4}", aircraft):
            raise ValueError("Invalid ICAO aircraft designator")
        departs, arrives = local_time(self["departs"]), local_time(self["arrives"])
        offset = self["offset"]
        if offset and offset not in DAY_OFFSETS:
            raise ValueError("Unrecognized arrival day")
        arrival_day = DAY_OFFSETS.get(offset, 0 if arrives else None)
        return Flight(operator, number, aircraft, departs, arrives, arrival_day, via)

    def aliases(self) -> set[str]:
        # DEI 011 describes only part of a through service.
        if (self["marker"] or self["dei"]) and self["dei"] != "011":
            return duplicate_numbers(self["duplicates"])
        return set()


@dataclass(slots=True)
class Route:
    # A day and published number uniquely identify a service within a directed pair.
    daily: dict[tuple[str, str], Flight] = field(default_factory=dict)
    # Keep codeshare references folded across days. A global WDF file can
    # name several million marketing instances that won't reach the output.
    references: list[tuple[str, str, tuple[str, ...]]] = field(default_factory=list)

    def add(self, flight: Flight, days: str, aliases: set[str], counts: Counter) -> None:
        aliases.discard(flight.number)
        if aliases:
            self.references.append((days, flight.number, tuple(aliases)))
        for day in days:
            key = (day, flight.number)
            existing = self.daily.get(key)
            if existing is not None:
                if existing != flight:
                    raise ValueError("Conflicting records for the same route, day and flight")
                counts["repeated_instances"] += 1
            self.daily[key] = flight

    def alias_map(self) -> dict[tuple[str, str], str]:
        aliases = {}
        for days, number, references in self.references:
            for day in days:
                for alias in references:
                    previous = aliases.setdefault((day, alias), number)
                    if previous != number:
                        raise ValueError("Two operators claim the same codeshare on one day")
        return aliases

    def flights(self, counts: Counter, departures: set[tuple[str, str, str]]) -> list[dict]:
        grouped = defaultdict(list)
        aliases = self.alias_map()
        for key, flight in self.daily.items():
            day, number = key
            if key in aliases:
                if (day, aliases[key]) in aliases:
                    raise ValueError("Conflicting operating-flight references")
                counts["duplicate_aliases"] += 1
                continue
            if number[:2] != flight.airline:
                # Shared designator filings may also be present under the
                # operator's own code. Require a matching native service,
                # local times, equipment, suffix and operator to collapse it.
                native = flight.airline + number[2:]
                other = self.daily.get((day, native))
                if (
                    other
                    and (day, native) not in aliases
                    and flight.departs
                    and flight.arrives
                    and other == replace(flight, number=native)
                ):
                    counts["duplicate_shared"] += 1
                    continue
            grouped[flight].append(day)
            departures.add((day, flight.airline, number))
            counts["route_instances"] += 1
            if flight.via:
                counts["through_instances"] += 1
            if not flight.departs:
                counts["missing_departure_time"] += 1
            if not flight.aircraft:
                counts["missing_aircraft"] += 1
        rows = [f.as_json("".join(sorted(days))) for f, days in grouped.items()]
        return sorted(rows, key=lambda f: (f.get("departs", "99"), f["number"], f["days"]))


def convert(
    source: Iterable[str],
    monday: date,
    *,
    complete: bool = False,
    include_through: bool = False,
    headerless: bool = False,
    delimiter: str = ",",
    carrier_map: dict[str, str] | None = None,
    snapshot: date | None = None,
    counts: Counter | None = None,
    policy: ServicePolicy = PASSENGERS,
) -> dict:
    """Read one WDF snapshot and group its qualifying flights by airport pair."""
    if monday.weekday() != 0:
        raise ValueError("The requested week must start on Monday")
    week = tuple(monday + timedelta(days=i) for i in range(7))
    counts = counts if counts is not None else Counter()
    counts.clear()
    for key in ("input_rows", "route_instances", "through_instances", "departures"):
        counts[key] = 0
    carrier_map = carrier_map or {}
    routes = defaultdict(Route)
    reader = csv.reader(source, delimiter=delimiter, strict=True)
    header = None if headerless else next(reader, [])
    indices = column_indices(header, include_through)
    width = 53 if header is None else len(header)

    for row in reader:
        if not row:
            continue
        counts["input_rows"] += 1

        try:
            if len(row) != width:
                raise ValueError(f"Expected {width} columns, received {len(row)}")
            record = Record(row, indices)
            exclusion = record.exclusion(include_through, policy)
            if exclusion:
                counts[exclusion] += 1
                continue
            days = record.operating_days(week)
            if not days:
                counts["out_of_week"] += 1
                continue

            origin, destination = record["origin"], record["destination"]
            if not all(re.fullmatch(r"[A-Z]{3}", p) for p in (origin, destination)):
                raise ValueError("Expected three-letter IATA airport codes")
            if origin == destination:
                counts["same_airport"] += 1
                continue
            flight = record.flight(carrier_map)
            routes[origin, destination].add(flight, days, record.aliases(), counts)
        except ValueError as exc:
            raise ValueError(f"WDF line {reader.line_num}: {exc}") from exc

    result = []
    # A→B and a through service A→B→C on the same flight represent one
    # physical departure from A. Bound the set's memory by clearing per origin.
    departures = set()
    current_origin = None
    for origin, destination in sorted(routes):
        if origin != current_origin:
            counts["departures"] += len(departures)
            departures.clear()
            current_origin = origin
        try:
            flights = routes.pop((origin, destination)).flights(counts, departures)
        except ValueError as exc:
            raise ValueError(f"WDF route {origin}–{destination}: {exc}") from exc
        result.append(
            {
                "from": origin,
                "to": destination,
                "complete": complete,
                "sources": ["wdf"],
                "flights": flights,
            }
        )
    counts["departures"] += len(departures)
    counts["routes"] = len(result)
    title = "OAG World Direct Flights"
    if snapshot:
        title += f" ({snapshot.isoformat()})"
    return {
        "week": monday.isoformat(),
        "sources": {"wdf": {"title": title, "url": LAYOUT_URL}},
        "routes": result,
    }


def load_carrier_map(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    mapping = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(mapping, dict):
        raise TypeError("--carrier-map must contain a JSON object")
    for key, code in mapping.items():
        if not key or key.strip().upper() != key or not isinstance(code, str):
            raise ValueError("Expected uppercase designators mapped to IATA strings")
        iata(code, {})
    return mapping


def write_snapshot(path: Path, payload: dict) -> None:
    # A failed validation or interrupted write must preserve the previous file.
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as handle:
            temp = Path(handle.name)
            json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="local WDF CSV")
    parser.add_argument("--week", required=True, type=date.fromisoformat, help="Monday, YYYY-MM-DD")
    parser.add_argument("--output", required=True, type=Path, help="private output JSON")
    parser.add_argument("--snapshot", type=date.fromisoformat, help="WDF snapshot date, YYYY-MM-DD")
    parser.add_argument(
        "--complete", action="store_true", help="assert full weekly coverage of every exported pair"
    )
    parser.add_argument(
        "--include-through",
        action="store_true",
        help="include checked same-number services with stops",
    )
    parser.add_argument(
        "--headerless", action="store_true", help="use the exact 53-column WDF order"
    )
    parser.add_argument("--carrier-map", type=Path, help="verified carrier-to-IATA JSON map")
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--delimiter", choices=[",", "|", ";", "tab"], default=",")
    args = parser.parse_args(argv)
    try:
        for filename in (args.input, args.carrier_map):
            if filename and args.output.resolve() == filename.resolve():
                raise ValueError("Input and output paths must be distinct")
        counts = Counter()
        with args.input.open(encoding=args.encoding, newline="") as source:
            payload = convert(
                source,
                args.week,
                complete=args.complete,
                include_through=args.include_through,
                headerless=args.headerless,
                delimiter="\t" if args.delimiter == "tab" else args.delimiter,
                carrier_map=load_carrier_map(args.carrier_map),
                snapshot=args.snapshot,
                counts=counts,
            )
        print(json.dumps(counts, sort_keys=True), file=sys.stderr)
        if not payload["routes"]:
            raise ValueError("No eligible departures. Check the selected week and WDF layout")
        write_snapshot(args.output, payload)
    except (TypeError, ValueError, csv.Error, OSError, LookupError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
