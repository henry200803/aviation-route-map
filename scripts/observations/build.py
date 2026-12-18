"""Build a reproducible, independently licensed weekly sample of ADS-B movements."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
from time import perf_counter
import urllib.request
from zoneinfo import ZoneInfo

import duckdb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "observations"
RELEASE = json.loads((HERE / "release.json").read_text(encoding="utf8"))
WEEK = dt.date.fromisoformat(RELEASE["week"])


def verify(path: Path) -> None:
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != RELEASE["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {path}: {digest}")


def download(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_suffix(".part")
    with urllib.request.urlopen(RELEASE["url"], timeout=90) as response:
        with staging.open("wb") as writer:
            shutil.copyfileobj(response, writer, length=1024 * 1024)
    verify(staging)
    staging.replace(path)


def airport_table(db: duckdb.DuckDBPyConnection, airports: Path) -> None:
    """Do not carry any localized names or alias data into the derivative database."""
    stations = []
    for row in json.loads(airports.read_text(encoding="utf8")):
        if not row.get("tz") or not row.get("icao") or not row.get("iata"):
            continue
        ZoneInfo(row["tz"])  # A missing zone must never silently become UTC.
        stations.append(
            (
                row["icao"],
                row["iata"],
                row["lat"],
                row["lon"],
                row.get("elevation"),
                row["tz"],
            )
        )
    db.execute(
        """
        CREATE TABLE stations (
            icao VARCHAR, iata VARCHAR, lat DOUBLE, lon DOUBLE, elevation DOUBLE, tz VARCHAR
        )
        """
    )
    db.executemany("INSERT INTO stations VALUES (?, ?, ?, ?, ?, ?)", stations)
    db.execute(
        """
        CREATE TABLE airports AS
        SELECT icao, iata, lat, lon, elevation / 0.3048 AS field_ft, tz
        FROM stations
        WHERE regexp_full_match(icao, '[A-Z]{4}') AND regexp_full_match(iata, '[A-Z]{3}')
        QUALIFY count(*) OVER (PARTITION BY icao) = 1
        """
    )


def build(source: Path, airports: Path, output: Path, threads: int) -> None:
    if WEEK.weekday() != 0:
        raise ValueError("The observation week must start on a Monday.")
    start = perf_counter()
    db = duckdb.connect()
    db.execute("SET threads = ?", [threads])
    db.execute("SET TimeZone = 'UTC'")
    db.execute("SET VARIABLE monday = ?", [WEEK])
    db.execute("SET VARIABLE source_file = ?", [str(source.resolve())])
    db.execute("SET VARIABLE carriers_file = ?", [str(HERE / "operators.csv")])
    airport_table(db, airports)
    for name in ("candidates", "locations", "weekly"):
        print(f"Running {name} …", flush=True)
        db.execute((HERE / f"{name}.sql").read_text(encoding="utf8"))
        print(f"Elapsed {perf_counter() - start:.1f}s", flush=True)

    summary = db.execute(
        """
        SELECT count(*), count(DISTINCT (origin, destination)), count(DISTINCT airline),
               count(departure), count(DISTINCT local_day)
        FROM sample
        """
    ).fetchone()
    n, routes, airlines, times, weekdays = summary
    if weekdays != 7 or not n or not 0 < times <= n:
        raise ValueError(f"Unexpected coverage: {summary}")
    invalid = db.execute(
        """
        WITH times AS (
            SELECT *, lag(coalesce(t1, t0)) OVER (
                PARTITION BY aircraft ORDER BY coalesce(t0, t1), id
            ) AS previous_end
            FROM sample
        )
        SELECT id FROM times
        WHERE coalesce(t0, t1) < previous_end
           OR excluded_service(callsign, equipment)
           OR NOT passenger_variant(equipment, variant, airline)
           OR NOT passenger_type(equipment)
           OR local_day <> latest_day
           OR (departure IS NOT NULL AND (
               NOT near0 OR missed0 > 8 OR
               NOT (ground0 OR altitude_ft BETWEEN -1200 AND 1800)
           ))
        LIMIT 1
        """
    ).fetchone()
    if invalid:
        raise ValueError(f"Review conflicting or ineligible track {invalid[0]}")
    print(f"{n:,} observations, {routes:,} routes, {airlines} operators, {times:,} times")
    for row in db.execute(
        """
        SELECT CASE WHEN fragment THEN 'fragment'
                    WHEN near0 AND near1 THEN 'both ends'
                    WHEN near0 OR near1 THEN 'one end'
                    ELSE 'airborne' END AS evidence, count(*)
        FROM sample GROUP BY evidence ORDER BY evidence
        """
    ).fetchall():
        print(f"  {row[0]}: {row[1]:,}")
    output.mkdir(parents=True, exist_ok=True)
    staging = output / "weekly.csv.tmp"
    with staging.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("from", "to", "airline", "number", "days", "type", "departs"))
        for row in db.execute(
            """
            SELECT origin, destination, airline, callsign,
                   string_agg(weekday::VARCHAR, '' ORDER BY weekday), equipment,
                   string_agg(coalesce(departure, ''), '|' ORDER BY weekday)
            FROM sample
            GROUP BY origin, destination, airline, callsign, equipment
            ORDER BY origin, destination, airline, callsign, equipment
            """
        ).fetchall():
            writer.writerow(row)
    staging.replace(output / "weekly.csv")
    period = {name: RELEASE[name] for name in ("week", "source", "title", "license")}
    (output / "period.json").write_text(
        json.dumps(period, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, default=WORK / "official.parquet")
    parser.add_argument("--airports", type=Path, default=ROOT / "public/data/airports.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data/observations")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if args.parquet.is_file():
        verify(args.parquet)
    else:
        print(f"Downloading the pinned quarterly release to {args.parquet} …")
        download(args.parquet)
    build(args.parquet, args.airports, args.output, args.threads)
