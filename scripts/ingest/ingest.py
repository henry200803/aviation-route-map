"""Merge local scheduled-passenger feeds into one AirAtlas departure week."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parents[2]
ROW_FORMATS = (".csv", ".ndjson", ".jsonl")
SERVICES = {"scheduled_passenger", "cargo", "charter", "extra", "other"}
ROLES = {"operating", "marketing"}
QUALITY = {"official", "licensed", "secondary", "unknown"}
BODIES = {"wide", "narrow", "other", "unknown"}
FLIGHT_KEYS = {"airline", "number", "days", "type", "body", "departs", "arrives", "arrivalDay", "via"}
ROW_KEYS = FLIGHT_KEYS | {
    "from",
    "to",
    "service",
    "role",
    "bookable",
    "date",
    "start",
    "end",
    "stops",
    "sourceTitle",
    "sourceUrl",
    "quality",
    "asOf",
    "complete",
}
CODE = re.compile(r"[A-Z]{3}")
AIRLINE = re.compile(r"(?![0-9]+$)[A-Z0-9]{2,3}")
NUMBER = re.compile(r"([A-Z0-9]{2}|[A-Z]{3})([0-9]{1,4})([A-Z]?)")
CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
TYPE = re.compile(r"[A-Z0-9]{2,4}")
PRIVATE_PARAMETERS = {
    "access_token",
    "token",
    "apikey",
    "api_key",
    "authorization",
    "signature",
    "x_amz_signature",
    "x_goog_signature",
    "subscription_key",
}


def require(test, reason: str):
    if not test:
        raise ValueError(reason)


def keys(obj, allowed: set[str], required: AbstractSet[str] = frozenset()):
    require(isinstance(obj, dict), "Expected an object")
    if obj.keys() - allowed:
        raise ValueError(f"Unexpected fields {obj.keys() - allowed}")
    if required - obj.keys():
        raise ValueError(f"Missing fields {required - obj.keys()}")


def unique_keys(items):
    row = dict(items)
    require(len(row) == len(items), "Duplicate JSON key")
    return row


@lru_cache(maxsize=4096)
def parse_date(value: str) -> date:
    d = date.fromisoformat(value)
    require(d.isoformat() == value, "Expected a local date in YYYY-MM-DD")
    return d


@lru_cache(maxsize=127)
def weekdays(value: str) -> str:
    require(
        isinstance(value, str)
        and value
        and set(value) <= set("1234567")
        and value == "".join(sorted(set(value))),
        "Expected ordered, unique weekdays 1–7",
    )
    return value


def local_days(row: dict, week: tuple[date, ...]) -> str:
    if "date" in row:
        require(not {"start", "end", "days"} & row.keys(), "Ambiguous date and recurrence")
        d = parse_date(row["date"])
        return str(d.isoweekday()) if week[0] <= d <= week[6] else ""
    start, end = parse_date(row["start"]), parse_date(row["end"])
    require(start <= end, "End precedes start")
    days = weekdays(row["days"])
    if start <= week[0] and end >= week[6]:
        return days
    return "".join(d for d in days if start <= week[int(d) - 1] <= end)


def unique(values) -> tuple:
    return tuple(sorted(set(values)))


@dataclass(frozen=True, slots=True)
class Flight:
    """Immutable values can be shared by all seven operating days."""

    airline: str
    number: str
    via: tuple
    type: str
    departs: str | None
    arrives: str | None
    arrivalDay: int | None
    body: str | None
    sources: tuple

    @classmethod
    def read(cls, row: dict, via: tuple, sources: tuple):
        airline = row["airline"]
        require(AIRLINE.fullmatch(airline), "Invalid operator")
        number = NUMBER.fullmatch(row["number"])
        require(number and not number[1].isdigit() and int(number[2]), "Invalid flight number")
        # Shared airline designators need not equal the actual operator.
        published = f"{number[1]}{int(number[2])}{number[3]}"
        aircraft = row.get("type", "")
        require(aircraft == "" or TYPE.fullmatch(aircraft), "Invalid aircraft designator")
        if "body" in row:
            require(row["body"] in BODIES, "Invalid aircraft class")
        for key in ("departs", "arrives"):
            if key in row:
                require(CLOCK.fullmatch(row[key]), f"Invalid {key}, expected HH:mm local")
        if "arrivalDay" in row:
            offset = row["arrivalDay"]
            require(type(offset) is int and -1 <= offset <= 3, "Invalid arrivalDay")
        return cls(
            airline,
            published,
            via,
            aircraft,
            row.get("departs"),
            row.get("arrives"),
            row.get("arrivalDay"),
            row.get("body"),
            sources,
        )

    def merge(self, other: Flight, day: str) -> Flight:
        if self == other:
            return self

        def combine(key: str):
            a, b = getattr(self, key), getattr(other, key)
            if a == b:
                return a
            # An empty stop list explicitly means nonstop. Offset zero is known.
            if key not in {"airline", "via"}:
                if a is None or a == "":
                    return b
                if b is None or b == "":
                    return a
                if key == "body" and "unknown" in (a, b):
                    return b if a == "unknown" else a
            raise ValueError(f"{self.number} weekday {day} has conflicting {key}")

        return Flight(
            combine("airline"),
            self.number,
            combine("via"),
            combine("type"),
            combine("departs"),
            combine("arrives"),
            combine("arrivalDay"),
            combine("body"),
            unique(self.sources + other.sources),
        )

    def export(self, days: list[str], route_sources: tuple) -> dict:
        item = {
            "airline": self.airline,
            "number": self.number,
            "days": "".join(sorted(days)),
            "type": self.type,
        }
        for key in ("departs", "arrives", "arrivalDay", "body"):
            if getattr(self, key) is not None:
                item[key] = getattr(self, key)
        if self.via:
            item["via"] = list(self.via)
        if self.sources != route_sources:
            item["sources"] = list(self.sources)
        return item


@dataclass(slots=True)
class Route:
    sources: set[str] = field(default_factory=set)
    daily: dict[tuple[str, str], Flight] = field(default_factory=dict)
    # A source claiming completeness must cover the union, including zero-flight pairs.
    claim: int | None = None

    def add(self, flight: Flight, days: str, counts: Counter, claim: set | None):
        for d in days:
            key = (flight.number, d)
            if claim is not None:
                claim.add(key)
            if key in self.daily:
                self.daily[key] = self.daily[key].merge(flight, d)
                counts["duplicates"] += 1
            else:
                self.daily[key] = flight

    def close_claim(self, keys: set):
        self.claim = len(keys) if self.claim is None else min(self.claim, len(keys))

    def export(self, origin: str, dest: str, counts: Counter, departures: dict) -> dict:
        if self.claim is not None:
            require(self.claim == len(self.daily), f"{origin}–{dest} contradicts a complete source")
            counts["complete_routes"] += 1
        groups = defaultdict(list)
        for (number, day), flight in self.daily.items():
            groups[flight].append(day)
            # An itinerary and its separately ticketed first sector share one takeoff.
            first = flight.via[0] if flight.via else dest
            key = (day, number, first)
            current = (
                flight.airline,
                flight.departs,
                flight.type,
                None if flight.body == "unknown" else flight.body,
            )
            previous = departures.get(key)
            if previous is not None:
                for name, a, b in zip(("operator", "time", "aircraft", "class"), previous, current):
                    if a and b and a != b:
                        raise ValueError(
                            f"Conflicting {name} for {number} {origin}–{first} weekday {day}: {a} / {b}"
                        )
                current = tuple(a or b for a, b in zip(previous, current))
            departures[key] = current
            counts["route_instances"] += 1
            counts["through_instances"] += bool(flight.via)
            counts["missing_time"] += not flight.departs
            counts["missing_type"] += not flight.type
        refs = unique(self.sources)
        flights = [f.export(days, refs) for f, days in groups.items()]
        flights.sort(key=lambda f: (f.get("departs", "99"), f["number"], f["days"]))
        return {
            "from": origin,
            "to": dest,
            "complete": self.claim is not None,
            "sources": list(refs),
            "flights": flights,
        }


class Batch:
    def __init__(self, monday: date, airports: set[str] | None = None):
        require(monday.weekday() == 0, "--week must be a Monday")
        self.week = tuple(monday + timedelta(days=i) for i in range(7))
        self.airports = airports
        self.routes: dict[tuple[str, str], Route] = defaultdict(Route)
        self.sources = {}
        self.source_ids = {}
        self.counts = Counter(
            dict.fromkeys(
                (
                    "files",
                    "input_rows",
                    "outside_week",
                    "other_services",
                    "marketing",
                    "restricted",
                    "duplicates",
                    "routes",
                    "complete_routes",
                    "route_instances",
                    "departures",
                    "through_instances",
                    "missing_time",
                    "missing_type",
                ),
                0,
            )
        )

    def source(self, title: str, url: str, quality=None, asOf=None):
        identity = title, url, quality, asOf
        if identity in self.source_ids:
            return self.source_ids[identity]
        require(isinstance(title, str) and title.strip(), "Missing source title")
        require(isinstance(url, str) and not any(ord(c) < 32 for c in url), "Invalid source URL")
        parsed = urlsplit(url)
        require(
            parsed.scheme in ("http", "https")
            and parsed.hostname
            and parsed.username is None
            and not any(c.isspace() for c in url),
            "Invalid public source URL",
        )
        if any(key.lower().replace("-", "_") in PRIVATE_PARAMETERS for key, _ in parse_qsl(parsed.query)):
            raise ValueError("Use the public source page instead of an authenticated or signed URL")
        item = {"title": title, "url": url}
        if quality is not None:
            require(quality in QUALITY, "Unknown source quality")
            item["quality"] = quality
        if asOf is not None:
            item["asOf"] = parse_date(asOf).isoformat()
        # Never expose local filenames or depend on file order for evidence identifiers.
        key = "s" + hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()[:16]
        require(key not in self.sources, "Source identifier collision")
        self.sources[key] = item
        self.source_ids[identity] = key
        return key

    def check_airport(self, code: str):
        require(CODE.fullmatch(code), "Expected a three-letter IATA airport")
        if self.airports is not None:
            require(code in self.airports, f"Airport {code} is missing from the catalog")

    def pair(self, row):
        origin, dest = row["from"], row["to"]
        self.check_airport(origin)
        self.check_airport(dest)
        require(origin != dest, "Identical endpoints")
        return origin, dest

    def flight(self, row, pair, evidence):
        via = row.get("via", [])
        require(isinstance(via, list), "via must list the ordered intermediate airports")
        if "stops" in row:
            require(type(row["stops"]) is int and row["stops"] == len(via), "Stops disagree with via")
        if via:
            for code in via:
                self.check_airport(code)
            require(len(set(pair + tuple(via))) == 2 + len(via), "Repeated airport in via")
        return Flight.read(row, tuple(via), evidence)

    def rows(self, records):
        # A flat-file completeness assertion applies to one pair across this file.
        claims = {}
        for line, row in records:
            self.counts["input_rows"] += 1
            try:
                keys(row, ROW_KEYS)
                require(row["service"] in SERVICES, "Unknown service")
                require(row["role"] in ROLES, "Unknown role")
                require(type(row["bookable"]) is bool, "bookable must be boolean")
                exclusion = None
                if row["service"] != "scheduled_passenger":
                    exclusion = "other_services"
                elif row["role"] != "operating":
                    exclusion = "marketing"
                elif not row["bookable"]:
                    exclusion = "restricted"
                if exclusion:
                    self.counts[exclusion] += 1
                    continue
                days = local_days(row, self.week)
                if not days:
                    self.counts["outside_week"] += 1
                    continue
                pair = self.pair(row)
                complete = row.get("complete", False)
                require(type(complete) is bool, "complete must be boolean")
                if pair not in claims:
                    claims[pair] = set() if complete else None
                require((claims[pair] is not None) == complete, f"Mixed coverage flags for {pair}")
                ref = self.source(row["sourceTitle"], row["sourceUrl"], row.get("quality"), row.get("asOf"))
                flight = self.flight(row, pair, (ref,))
                route = self.routes[pair]
                route.sources.add(ref)
                route.add(flight, days, self.counts, claims[pair])
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"line {line}: {exc}") from exc
        for pair, daily in claims.items():
            if daily is not None:
                self.routes[pair].close_claim(daily)

    def schedule(self, data: dict):
        keys(data, {"week", "sources", "routes"})
        require(data["week"] == self.week[0].isoformat(), "Schedule belongs to a different week")
        require(isinstance(data["sources"], dict) and isinstance(data["routes"], list), "Invalid schedule")
        ids = {}
        for name, source in data["sources"].items():
            keys(source, {"title", "url", "quality", "asOf"})
            ids[name] = self.source(**source)

        def refs(names):
            require(isinstance(names, list), "Source references must be an array")
            return unique(ids[name] for name in names)

        seen = set()
        for index, row in enumerate(data["routes"], 1):
            try:
                keys(row, {"from", "to", "complete", "sources", "flights"})
                pair = self.pair(row)
                require(pair not in seen, f"Duplicate route {pair}")
                seen.add(pair)
                require(type(row["complete"]) is bool and isinstance(row["flights"], list), "Invalid route")
                common = refs(row["sources"])
                require(common or row["flights"], "Empty route needs explicit evidence")
                route = self.routes[pair]
                route.sources.update(common)
                claim = set() if row["complete"] else None
                for item in row["flights"]:
                    keys(item, FLIGHT_KEYS | {"sources"}, {"type"})
                    self.counts["input_rows"] += 1
                    evidence = refs(item.get("sources", [])) or common
                    require(evidence, "Missing evidence for flight")
                    flight = self.flight(item, pair, evidence)
                    route.add(flight, weekdays(item["days"]), self.counts, claim)
                if claim is not None:
                    route.close_claim(claim)
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"route {index}: {exc}") from exc

    def read(self, path: Path):
        name = path.name.lower()
        reader = gzip.open if name.endswith(".gz") else open
        name = name.removesuffix(".gz")
        self.counts["files"] += 1
        try:
            with reader(path, "rt", encoding="utf-8-sig", newline="") as handle:
                if name.endswith(".json"):
                    self.schedule(json.load(handle, object_pairs_hook=unique_keys))
                elif name.endswith(".csv"):
                    self.rows(csv_rows(handle))
                elif name.endswith((".ndjson", ".jsonl")):
                    self.rows(ndjson_rows(handle))
                else:
                    raise ValueError("Unsupported input format")
        except (TypeError, KeyError, ValueError, csv.Error, EOFError, OSError) as exc:
            raise ValueError(f"{path}: {exc}") from exc

    def finish(self) -> dict:
        require(self.routes, "No eligible schedules for this week")
        rows, departures, current = [], {}, None
        for origin, dest in sorted(self.routes):
            if origin != current:
                self.counts["departures"] += len(departures)
                departures.clear()
                current = origin
            route = self.routes.pop((origin, dest))
            rows.append(route.export(origin, dest, self.counts, departures))
        self.counts["departures"] += len(departures)
        self.counts["routes"] = len(rows)
        self.counts["sources"] = len(self.sources)
        return {
            "week": self.week[0].isoformat(),
            "sources": dict(sorted(self.sources.items())),
            "routes": rows,
        }


def csv_rows(handle):
    reader = csv.reader(handle, strict=True)
    header = next(reader, [])
    require(header and len(header) == len(set(header)), "Expected distinct CSV column names")
    keys(dict.fromkeys(header), ROW_KEYS)
    for values in reader:
        if not values:
            continue
        try:
            require(len(header) == len(values), "Wrong number of columns")
            row = {k: v for k, v in zip(header, values) if v != ""}
            for key in ("bookable", "complete"):
                if key in row:
                    require(row[key] in ("true", "false"), f"Expected true/false for {key}")
                    row[key] = row[key] == "true"
            for key in ("stops", "arrivalDay"):
                if key in row:
                    row[key] = int(row[key])
            if "via" in row:
                row["via"] = row["via"].split("|")
            yield reader.line_num, row
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc


def ndjson_rows(handle):
    for line, text in enumerate(handle, 1):
        if text.strip():
            try:
                yield line, json.loads(text, object_pairs_hook=unique_keys)
            except ValueError as exc:
                raise ValueError(f"line {line}: {exc}") from exc


def inputs(paths: list[Path]) -> list[Path]:
    files = set()
    for path in paths:
        if path.is_dir():
            matches = []
            for child in path.rglob("*"):
                name = child.name.lower().removesuffix(".gz")
                if child.is_file() and (name == "schedules.json" or name.endswith(ROW_FORMATS)):
                    matches.append(child.resolve())
            require(matches, f"No supported input in {path}")
            files.update(matches)
        else:
            files.add(path.resolve(strict=True))
    return sorted(files)


def save(path: Path, payload: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
        temp.replace(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="CSV, NDJSON, weekly JSON, gzip or directory")
    parser.add_argument("--week", required=True, type=parse_date, help="local departure Monday, YYYY-MM-DD")
    parser.add_argument("--airports", type=Path, help="optional strict AirAtlas airports.json catalog")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="validate and report without writing")
    action.add_argument("--output", type=Path, help="private weekly JSON file outside this repository")
    args = parser.parse_args(argv)
    try:
        files = inputs(args.inputs)
        airports = None
        if args.airports:
            airports = {a["iata"] for a in json.loads(args.airports.read_text(encoding="utf-8-sig"))}
        if args.output:
            target = args.output.resolve()
            require(not target.is_relative_to(ROOT), "Keep staging output outside this repository")
            require(
                target not in files and (not args.airports or target != args.airports.resolve()),
                "Input and output must be distinct",
            )
        batch = Batch(args.week, airports)
        for file in files:
            batch.read(file)
        payload = batch.finish()
        if args.output:
            save(target, payload)
        print(json.dumps(batch.counts, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
