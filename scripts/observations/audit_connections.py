"""Find repeated same-aircraft through-flight candidates for manual review only."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
from statistics import median, quantiles
from typing import NamedTuple

import duckdb

from build import HERE, RELEASE, ROOT, WORK, airport_table, verify
from estimate import START, END, STAGES, WEEKS, cache_path

OUT = ROOT / "data/connection-audit"


class Leg(NamedTuple):
    id: int
    origin: str
    destination: str
    airline: str
    callsign: str
    equipment: str
    day: date
    start: datetime
    end: datetime
    near0: bool
    near1: bool
    length: float


class Movement(NamedTuple):
    day: date
    equipment: str
    minutes: tuple[float, ...]
    anchored: bool


def screen(db: duckdb.DuckDBPyConnection, source: Path, airports: Path, refresh: bool) -> list[str]:
    """Reuse the observation rules and retain only non-identifying track offsets locally."""
    cache = WORK / "connections-v1" / cache_path(airports).name
    cache.mkdir(parents=True, exist_ok=True)
    files = []
    db.execute("SET VARIABLE source_file = ?", [str(source.resolve())])
    db.execute("SET VARIABLE carriers_file = ?", [str(HERE / "operators.csv")])
    airport_table(db, airports)
    for offset in range(WEEKS):
        monday = START + timedelta(weeks=offset)
        target = cache / f"{monday.isoformat()}.parquet"
        files.append(str(target.resolve()))
        if target.exists() and not refresh:
            continue
        print(f"Validating flight legs for {monday} …", flush=True)
        db.execute("SET VARIABLE monday = ?", [monday])
        db.execute("BEGIN TRANSACTION")
        for stage in STAGES:
            db.execute((HERE / f"{stage}.sql").read_text(encoding="utf8"))
        staging = target.with_suffix(".tmp")
        db.execute("SET VARIABLE target_file = ?", [str(staging.resolve())])
        db.execute(
            """
            COPY (
                SELECT id, origin, destination, airline, callsign, local_day, weekday,
                       equipment, t0, t1, near0, near1, ground0, ground1, length_km
                FROM sample
                WHERE NOT fragment AND (near0 OR near1) AND t0 IS NOT NULL AND t1 IS NOT NULL
                ORDER BY id
            ) TO (getvariable('target_file')) (FORMAT PARQUET, COMPRESSION ZSTD)
            """
        )
        db.execute("ROLLBACK")
        staging.replace(target)
    return files


def adjacency(db: duckdb.DuckDBPyConnection, source: Path, refresh: bool) -> str:
    """Pair consecutive source tracks only within one confirmed registration/address."""
    target = WORK / "connections-v1" / f"adjacent-{START}-{RELEASE['sha256'][:12]}.parquet"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or refresh:
        staging = target.with_suffix(".tmp")
        db.execute("SET VARIABLE target_file = ?", [str(staging.resolve())])
        db.execute("SET VARIABLE source_file = ?", [str(source.resolve())])
        db.execute("SET VARIABLE earliest = ?", [START - timedelta(days=2)])
        db.execute("SET VARIABLE latest = ?", [END + timedelta(days=3)])
        print("Checking chronological adjacency across raw tracks …", flush=True)
        db.execute(
            """
            COPY (
                WITH raw AS (
                    SELECT file_row_number AS id, Reg, ICAO_Hex, Callsign,
                           coalesce(try_cast(Track_Origin_DateTime_UTC AS TIMESTAMP),
                                    try_cast(Track_Destination_DateTime_UTC AS TIMESTAMP)) AS first_seen
                    FROM read_parquet(getvariable('source_file'), file_row_number = true)
                    WHERE first_seen BETWEEN getvariable('earliest') AND getvariable('latest')
                      AND regexp_full_match(ICAO_Hex, 'icaohex-[0-9a-f]{6}')
                      AND ICAO_Hex NOT IN ('icaohex-000000','icaohex-ffffff')
                ), consecutive AS (
                    SELECT id, lead(id) OVER w AS next_id, Reg, lead(Reg) OVER w AS next_reg,
                           Callsign, lead(Callsign) OVER w AS next_call
                    FROM raw WINDOW w AS (PARTITION BY ICAO_Hex ORDER BY first_seen, id)
                )
                SELECT id, next_id FROM consecutive
                WHERE regexp_full_match(Reg, '[A-Z0-9-]{3,12}') AND Reg = next_reg
                  AND Reg NOT IN ('---','NAN','UNKNOWN','NONE','NIL')
                  AND Callsign = next_call
                  AND regexp_full_match(Callsign, '[A-Z]{3}[0-9][0-9A-Z]{0,4}')
                ORDER BY id
            ) TO (getvariable('target_file')) (FORMAT PARQUET, COMPRESSION ZSTD)
            """
        )
        staging.replace(target)
    return str(target.resolve())


def connect(db: duckdb.DuckDBPyConnection, files: list[str], adjacency_file: str):
    """Use a wider time interval for identifying cycles than for accepting stops."""
    db.execute("SET VARIABLE files = ?", [files])
    db.execute("SET VARIABLE links = ?", [adjacency_file])
    db.execute(
        """
        CREATE TABLE legs AS FROM read_parquet(getvariable('files'));
        CREATE TABLE links AS
        SELECT a.id AS id, b.id AS next_id
        FROM read_parquet(getvariable('links')) l
        JOIN legs a ON l.id = a.id JOIN legs b ON l.next_id = b.id
        WHERE a.airline = b.airline AND a.callsign = b.callsign AND a.equipment = b.equipment
          AND a.destination = b.origin AND a.near1 AND b.near0
          AND b.t0 - a.t1 BETWEEN INTERVAL 8 MINUTES AND INTERVAL 240 MINUTES;
        """
    )
    coverage = db.execute(
        "SELECT count(*), count(DISTINCT local_day), count(DISTINCT id) FROM legs"
    ).fetchall()[0]
    if coverage[1] != WEEKS * 7 or coverage[0] != coverage[2]:
        raise ValueError(f"Unexpected observation window {coverage}")
    links = dict(db.execute("SELECT * FROM links ORDER BY id").fetchall())
    rows = db.execute(
        """
        SELECT id, origin, destination, airline, callsign, equipment,
               local_day, t0, t1, near0, near1, length_km
        FROM legs WHERE id IN (SELECT id FROM links UNION SELECT next_id FROM links)
        """
    ).fetchall()
    return {row[0]: Leg(*row) for row in rows}, links, coverage[0]


def distance(a, b):
    y0, y1 = math.radians(a["lat"]), math.radians(b["lat"])
    delta = math.radians(b["lon"] - a["lon"])
    value = math.sin((y1 - y0) / 2) ** 2 + math.cos(y0) * math.cos(y1) * math.sin(delta / 2) ** 2
    return 12742.0176 * math.asin(math.sqrt(min(1.0, value)))


def collect(legs, links, airports, network):
    """Collect all contiguous two-to-four-leg slices of a non-circular rotation."""
    events = defaultdict(dict)
    diagnostics = Counter()
    for first in sorted(set(links) - set(links.values())):
        chain = [legs[first]]
        while chain[-1].id in links:
            chain.append(legs[links[chain[-1].id]])
        route = [chain[0].origin] + [leg.destination for leg in chain]
        if len({airports[code]["cityId"] for code in route}) != len(route):
            diagnostics["circular_runs"] += 1
            continue
        if chain[-1].end - chain[0].start > timedelta(hours=30) or len(chain) > 6:
            diagnostics["long_runs"] += 1
            continue
        for i in range(len(chain) - 1):
            for j in range(i + 2, min(i + 4, len(chain)) + 1):
                part = chain[i:j]
                path = tuple(route[i : j + 1])
                a, b = part[0], part[-1]
                if path[0] not in network or path[-1] not in network:
                    continue
                durations = tuple(
                    (right.start - left.end).total_seconds() / 60
                    for left, right in zip(part, part[1:])
                )
                if min(durations) < 15 or max(durations) > 210:
                    continue
                direct = distance(airports[path[0]], airports[path[-1]])
                if direct < 150 or sum(p.length for p in part) > 1.5 * direct + 50:
                    continue
                diagnostics["eligible_slices"] += 1
                # Duplicate same-day chains are ambiguous. Drop the day entirely.
                record = events[path, a.airline, a.callsign]
                if a.day in record:
                    record[a.day] = None
                    diagnostics["ambiguous_days"] += 1
                else:
                    record[a.day] = Movement(a.day, a.equipment, durations, a.near0 and b.near1)
    return events, diagnostics


def spread(values):
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return q3 - q1


def stable(events):
    """Check recurrence per local weekday and stop, including the last three weeks."""
    days = defaultdict(list)
    for movement in events.values():
        if movement:
            days[movement.day.isoweekday()].append(movement)
    valid = {}
    for weekday, group in sorted(days.items()):
        if len(group) < 4 or max(m.day for m in group) < END - timedelta(days=20):
            continue
        if sum(m.anchored for m in group) < 3:
            continue
        if any(
            median(times) > 180 or spread(times) > 35
            for times in zip(*(m.minutes for m in group))
        ):
            continue
        valid[weekday] = group
    return valid


def verified_paths(directory: Path):
    paths, direct, weeks = set(), set(), set()
    for file in sorted(directory.glob("*/schedules.json")):
        source = json.loads(file.read_text(encoding="utf-8-sig"))
        weeks.add(source["week"])
        for row in source["routes"]:
            for flight in row["flights"]:
                if not flight.get("days"):
                    continue
                via = flight.get("via")
                if via:
                    paths.add((row["from"], *via, row["to"]))
                else:
                    direct.add((row["from"], row["to"]))
    if len(weeks) != 1:
        raise ValueError(f"Review the verified schedule week(s): {weeks}")
    return paths, direct, weeks.pop()


def classify(events, airports, network, verified, direct):
    market = {(a, b) for a, row in network.items() for b in row["destinations"]}
    through = {(path[0], path[-1]) for path in verified}
    verified_gaps = Counter(a for a, _ in through - market - direct)
    rows = []
    for (path, airline, call), records in sorted(events.items()):
        checked = stable(records)
        if not checked:
            continue
        a, z = path[0], path[-1]
        segments = list(zip(path, path[1:]))
        offered = sum(pair in market for pair in segments)
        through_only = network[a].get("throughOnly")
        if (a, z) in market or (a, z) in direct:
            status = "nonstop_known"
        elif (a, z) in through:
            status = "other_via_verified"
        else:
            status = "unverified_market"
        if path in verified:
            status = "via_verified"
        all_events = [entry for group in checked.values() for entry in group]
        medians = [round(median(times)) for times in zip(*(m.minutes for m in all_events))]
        types = Counter(m.equipment for m in all_events)
        rows.append(
            {
                "from": a, "via": "|".join(path[1:-1]), "to": z,
                "fromCountry": airports[a]["country"], "toCountry": airports[z]["country"],
                "operator": airline, "callsign": call,
                "days": "".join(map(str, checked)),
                "support": "|".join(str(len(group)) for group in checked.values()),
                "observations": len(all_events),
                "weeksSeen": len({m.day.isocalendar().week for m in all_events}),
                "bothEndsNear": sum(m.anchored for m in all_events),
                "stopMinutes": "|".join(map(str, medians)),
                "types": "|".join(sorted(types, key=lambda t: (-types[t], t))),
                "directKm": round(distance(airports[a], airports[z])),
                "pathKm": round(sum(distance(airports[x], airports[y]) for x, y in segments)),
                "legs": len(segments), "listedLegs": offered,
                "listedNonstop": int((a, z) in market),
                "verifiedNonstop": int((a, z) in direct),
                "verifiedThroughPair": int((a, z) in through),
                "originThroughOnly": through_only,
                "originVerifiedThroughOnly": verified_gaps[a],
                "status": status,
            }
        )
    return rows, verified_gaps


def summaries(rows, network, airports, verified_gaps):
    """Count endpoint markets once. Origin totals give no evidence of a specific sale."""
    groups = defaultdict(list)
    for row in rows:
        if row["status"] == "unverified_market":
            groups[row["from"], row["to"]].append(row)
    missing = []
    by_origin = Counter()
    all_listed = Counter()
    country_pairs = defaultdict(Counter)
    for (a, z), group in sorted(groups.items()):
        best = min(
            group,
            key=lambda r: (
                r["listedLegs"] != r["legs"], -r["weeksSeen"], -r["observations"],
                -r["bothEndsNear"], r["via"], r["callsign"],
            ),
        )
        listed = best["listedLegs"] == best["legs"]
        positive = (best["originThroughOnly"] or 0) > 0
        by_origin[a] += 1
        all_listed[a] += int(listed)
        counts = country_pairs[best["fromCountry"], best["toCountry"]]
        counts["markets"] += 1
        counts["everyLegListed"] += int(listed)
        counts["originReportsThroughOnly"] += int(positive)
        counts["bothSignals"] += int(listed and positive)
        counts["longHaul"] += int(best["directKm"] >= 5000)
        missing.append(
            {
                "from": a, "to": z, "fromCountry": best["fromCountry"],
                "toCountry": best["toCountry"], "paths": len({r["via"] for r in group}),
                "candidates": len(group), "exampleVia": best["via"],
                "exampleOperator": best["operator"], "exampleCallsign": best["callsign"],
                "exampleObservations": best["observations"], "directKm": best["directKm"],
                "everyLegListed": int(listed), "originThroughOnly": best["originThroughOnly"],
                "status": "review_only",
            }
        )
    origins = [
        {
            "origin": a, "country": airports[a]["country"],
            "reportedThroughOnly": network[a].get("throughOnly"),
            "verifiedEndpointsWithoutNonstop": verified_gaps[a],
            "unverifiedEndpoints": by_origin[a], "everyLegListed": all_listed[a],
        }
        for a in sorted(network)
        if network[a].get("throughOnly") or verified_gaps[a] or by_origin[a]
    ]
    countries = [
        {
            "fromCountry": x, "toCountry": y, "markets": value["markets"],
            "everyLegListed": value["everyLegListed"],
            "originReportsThroughOnly": value["originReportsThroughOnly"],
            "bothSignals": value["bothSignals"], "atLeast5000km": value["longHaul"],
        }
        for (x, y), value in sorted(
            country_pairs.items(), key=lambda item: (-item[1]["markets"], item[0])
        )
    ]
    return missing, origins, countries


def write_table(path: Path, records: list[dict]) -> None:
    if not records:
        raise ValueError(f"The audit returned no records for {path.name}. Review the inputs.")
    staging = path.with_suffix(".csv.tmp")
    with staging.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    staging.replace(path)


def produce(airports, network_path, verified_dir, events, diagnostics, output: Path):
    data = json.loads(network_path.read_text(encoding="utf-8-sig"))
    network = data["airports"]
    verified, direct, week = verified_paths(verified_dir)
    rows, verified_gaps = classify(events, airports, network, verified, direct)
    missing, origins, countries = summaries(rows, network, airports, verified_gaps)
    output.mkdir(parents=True, exist_ok=True)
    write_table(output / "candidates.csv", rows)
    write_table(output / "markets.csv", missing)
    write_table(output / "origins.csv", origins)
    write_table(output / "countries.csv", countries)
    scope = json.dumps([sorted(verified), sorted(direct)], separators=(",", ":"))
    meta = {
        "purpose": "Audit clues only. No proof of ticket sales, passenger continuity or current service.",
        "source": RELEASE["source"], "license": RELEASE["license"],
        "networkSource": data["source"], "networkDate": data["date"],
        "verifiedWeek": week,
        "observations": {"start": START.isoformat(), "end": END.isoformat(), "weeks": WEEKS},
        "inputs": {
            "networkSHA256": hashlib.sha256(network_path.read_bytes()).hexdigest(),
            "verifiedPathsSHA256": hashlib.sha256(scope.encode("ascii")).hexdigest(),
            "verifiedThroughPaths": len(verified),
            "verifiedNonstopPairs": len(direct),
            "reportedThroughOnly": sum(x.get("throughOnly") or 0 for x in network.values()),
            "reportingOrigins": sum(bool(x.get("throughOnly")) for x in network.values()),
        },
        "screen": dict(diagnostics),
        "candidateRows": len(rows),
        "candidatePaths": len({(r["from"], r["via"], r["to"]) for r in rows}),
        "candidatePairs": len({(r["from"], r["to"]) for r in rows}),
        "byLegCount": dict(sorted(Counter(r["legs"] for r in rows).items())),
        "byStatus": dict(sorted(Counter(r["status"] for r in rows).items())),
        "unverifiedPairs": len(missing),
        "unverifiedOrigins": len({r["from"] for r in missing}),
        "unverifiedCrossBorder": sum(r["fromCountry"] != r["toCountry"] for r in missing),
        "unverifiedWithBothSignals": sum(r["bothSignals"] for r in countries),
        "unverifiedCrossBorderWithBothSignals": sum(
            r["bothSignals"] for r in countries if r["fromCountry"] != r["toCountry"]
        ),
        "atOriginsReportingZero": sum(
            r["unverifiedEndpoints"] for r in origins if r["reportedThroughOnly"] == 0
        ),
        "originsAboveReportedCount": sum(
            r["unverifiedEndpoints"] > r["reportedThroughOnly"]
            for r in origins if r["reportedThroughOnly"] is not None
        ),
        "maximumOverlapIfComparable": sum(
            min(r["reportedThroughOnly"], r["unverifiedEndpoints"])
            for r in origins if r["reportedThroughOnly"] is not None
        ),
    }
    text = json.dumps(meta, ensure_ascii=False, indent=2)
    (output / "summary.json").write_text(text + "\n", encoding="utf8", newline="\n")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, default=WORK / "official.parquet")
    parser.add_argument("--airports", type=Path, default=ROOT / "public/data/airports.json")
    parser.add_argument("--network", type=Path, default=ROOT / "data/network/network.json")
    parser.add_argument("--verified", type=Path, default=ROOT / "data/verified")
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--refresh", action="store_true", help="Rebuild local evidence indexes")
    args = parser.parse_args()
    verify(args.parquet)
    stations = {a["iata"]: a for a in json.loads(args.airports.read_text(encoding="utf-8-sig"))}
    current = json.loads(args.network.read_text(encoding="utf-8-sig"))["airports"]
    with duckdb.connect() as connection:
        connection.execute("SET threads = ?", [args.threads])
        connection.execute("SET TimeZone = 'UTC'")
        index = adjacency(connection, args.parquet, args.refresh)
        paths = screen(connection, args.parquet, args.airports, args.refresh)
        records, edges, leg_count = connect(connection, paths, index)
    sequences, stats = collect(records, edges, stations, current)
    stats.update({"screened_legs": leg_count, "raw_links": len(edges)})
    produce(stations, args.network, args.verified, sequences, stats, args.output)
