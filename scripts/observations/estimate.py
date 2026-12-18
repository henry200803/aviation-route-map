"""Estimate recurring weekday service from eight separately screened local weeks."""

from __future__ import annotations

import argparse
import csv
from datetime import timedelta
import hashlib
import json
from pathlib import Path

import duckdb

from build import HERE, RELEASE, ROOT, WEEK, WORK, airport_table, download, verify

WEEKS = 8
START = WEEK - timedelta(weeks=WEEKS - 1)
END = WEEK + timedelta(days=6)
STAGES = ("candidates", "locations", "weekly")


def cache_path(airports: Path) -> Path:
    key = hashlib.sha256(RELEASE["sha256"].encode())
    for path in [airports, HERE / "build.py", HERE / "operators.csv"] + [
        HERE / f"{stage}.sql" for stage in STAGES
    ]:
        key.update(path.read_bytes())
    return WORK / "estimate-v1" / key.hexdigest()[:16]


def screen_weeks(source: Path, airports: Path, threads: int, refresh: bool) -> list[str]:
    """Rerun the four-week lookback for every target week. Cache only screened facts."""
    cache = cache_path(airports)
    cache.mkdir(parents=True, exist_ok=True)
    files = []
    with duckdb.connect() as db:
        db.execute("SET threads = ?", [threads])
        db.execute("SET TimeZone = 'UTC'")
        db.execute("SET VARIABLE source_file = ?", [str(source.resolve())])
        db.execute("SET VARIABLE carriers_file = ?", [str(HERE / "operators.csv")])
        airport_table(db, airports)
        for offset in range(WEEKS):
            monday = START + timedelta(weeks=offset)
            target = cache / f"{monday.isoformat()}.parquet"
            files.append(str(target.resolve()))
            if target.exists() and not refresh:
                continue
            print(f"Screening week of {monday} …", flush=True)
            db.execute("SET VARIABLE monday = ?", [monday])
            # Isolate each run so a Tuesday in a later week cannot corroborate
            # a service for the previous week.
            db.execute("BEGIN TRANSACTION")
            for stage in STAGES:
                db.execute((HERE / f"{stage}.sql").read_text(encoding="utf8"))
            staging = target.with_suffix(".tmp")
            db.execute("SET VARIABLE target_file = ?", [str(staging.resolve())])
            db.execute(
                """
                COPY (
                    SELECT origin, destination, airline, callsign, local_day, weekday,
                           equipment, departure, near0, near1, fragment
                    FROM sample
                    ORDER BY origin, destination, airline, callsign, local_day
                ) TO (getvariable('target_file')) (FORMAT PARQUET, COMPRESSION ZSTD)
                """
            )
            count = db.execute("SELECT count(*) FROM sample").fetchall()[0][0]
            db.execute("ROLLBACK")
            staging.replace(target)
            print(f"  {count:,} retained observations", flush=True)
    return files


def prepare(db: duckdb.DuckDBPyConnection, files: list[str], network: Path) -> None:
    """Load the directional network as an eligibility check, without its flight counts."""
    data = json.loads(network.read_text(encoding="utf-8-sig"))
    pairs = [
        origin + destination
        for origin, airport in data["airports"].items()
        for destination in airport["destinations"]
    ]
    db.execute("SET VARIABLE first_monday = ?", [START])
    db.execute("SET VARIABLE paths = ?", [files])
    db.execute("SET VARIABLE pairs = ?", [pairs])
    db.execute(
        """
        CREATE TABLE network AS
        SELECT left(pair, 3) AS origin, right(pair, 3) AS destination
        FROM (SELECT unnest(getvariable('pairs')) AS pair);
        CREATE TABLE screened AS FROM read_parquet(getvariable('paths'));
        """
    )
    coverage = db.execute(
        """
        SELECT min(local_day), max(local_day), count(DISTINCT local_day),
               count(*) - count(DISTINCT (origin, destination, airline, callsign, local_day)),
               countif(weekday <> isodow(local_day))
        FROM screened
        """
    ).fetchall()[0]
    if coverage != (START, END, WEEKS * 7, 0, 0):
        raise ValueError(f"Missing or duplicate evidence: {coverage}. Rebuild with --refresh.")
    print(f"Network {data['date']} · {len(pairs):,} directed routes")


def export(db: duckdb.DuckDBPyConnection, output: Path) -> None:
    db.execute((HERE / "estimate.sql").read_text(encoding="utf8"))
    stats = db.execute(
        """
        SELECT count(*), count(DISTINCT (origin, destination)), count(DISTINCT airline),
               count(departure), countif(support >= 6), countif(support BETWEEN 4 AND 5),
               countif(support = 3), min(support), max(support)
        FROM estimates
        """
    ).fetchall()[0]
    n, pairs, operators, times, strong, moderate, limited, low, high = stats
    if not n or low < 3 or high > WEEKS or n != strong + moderate + limited:
        raise ValueError(f"Unexpected estimate coverage: {stats}")
    print(f"{n:,} estimated slots · {pairs:,} routes · {operators} operators · {times:,} times")
    print(f"6–8 weeks: {strong:,} · 4–5: {moderate:,} · 3: {limited:,}")
    output.mkdir(parents=True, exist_ok=True)
    staging = output / "weekly.csv.tmp"
    with staging.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("from", "to", "airline", "number", "days", "type", "departs", "support"))
        for row in db.execute(
            """
            SELECT origin, destination, airline, callsign,
                   string_agg(weekday::VARCHAR, '' ORDER BY weekday), equipment,
                   string_agg(coalesce(departure, ''), '|' ORDER BY weekday),
                   string_agg(support::VARCHAR, '|' ORDER BY weekday)
            FROM estimates
            GROUP BY origin, destination, airline, callsign, equipment
            ORDER BY origin, destination, airline, callsign, equipment
            """
        ).fetchall():
            writer.writerow(row)
    staging.replace(output / "weekly.csv")
    period = {
        "start": START.isoformat(),
        "end": END.isoformat(),
        "weeks": WEEKS,
        "source": RELEASE["source"],
        "title": RELEASE["title"],
        "license": RELEASE["license"],
    }
    (output / "period.json").write_text(
        json.dumps(period, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n"
    )


def holdout(db: duckdb.DuckDBPyConnection) -> None:
    """Measure repeat detection, not timetable accuracy, on a held-out eighth week."""
    print("Week 8 repeat detection grouped by weeks 1–7 evidence, before volume ranking")
    rows = db.execute(
        """
        WITH slots AS (
            SELECT origin, destination, airline, callsign, weekday,
                   countif(wk < 7) AS frequency, countif(wk = 7) AS seen,
                   countif(wk BETWEEN 4 AND 6) AS recent,
                   countif(wk < 7 AND NOT fragment) AS substantial
            FROM history GROUP BY ALL
        )
        SELECT CASE WHEN frequency >= 6 THEN '6–7' WHEN frequency >= 4 THEN '4–5'
                    ELSE '3' END AS support_group, count(*), countif(seen > 0)
        FROM slots
        WHERE frequency >= 3 AND recent > 0 AND substantial > 0
        GROUP BY support_group ORDER BY support_group
        """
    ).fetchall()
    for label, total, seen in rows:
        print(f"  {label} weeks: {seen:,} / {total:,} ({seen / total:.2%})")
    timed, deviation, within = db.execute(
        """
        WITH centers AS (
            SELECT origin, destination, airline, callsign, weekday,
                   round(median(minutes)) AS mid, count(minutes) AS timed
            FROM history WHERE wk < 7 GROUP BY ALL HAVING timed >= 3
        ), clocks AS (
            SELECT origin, destination, airline, callsign, weekday, mid, timed,
                   countif(wk < 7 AND abs(mid - minutes) <= 45) AS clustered,
                   countif(wk BETWEEN 3 AND 6 AND abs(mid - minutes) <= 45) AS recent,
                   max(minutes) FILTER (WHERE wk = 7) AS actual
            FROM history JOIN centers USING (origin, destination, airline, callsign, weekday)
            GROUP BY ALL
        )
        SELECT count(*), median(abs(actual - mid)), countif(abs(actual - mid) <= 45)
        FROM clocks
        WHERE clustered >= 3 AND clustered * 3 >= timed * 2 AND recent > 0 AND actual IS NOT NULL
        """
    ).fetchall()[0]
    if timed:
        print(f"Week 8 time check: {timed:,} slots, median absolute error {deviation:g} min, "
              f"{within/timed:.2%} within 45 min")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, default=WORK / "official.parquet")
    parser.add_argument("--airports", type=Path, default=ROOT / "public/data/airports.json")
    parser.add_argument("--network", type=Path, default=ROOT / "data/network/network.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data/estimates")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--refresh", action="store_true", help="Ignore cached weekly screening")
    parser.add_argument("--holdout", action="store_true", help="Report week 8 detection diagnostics")
    args = parser.parse_args()
    if args.parquet.exists():
        verify(args.parquet)
    else:
        download(args.parquet)
    week_files = screen_weeks(args.parquet, args.airports, args.threads, args.refresh)
    with duckdb.connect() as connection:
        connection.execute("SET threads = ?", [args.threads])
        prepare(connection, week_files, args.network)
        export(connection, args.output)
        if args.holdout:
            holdout(connection)
