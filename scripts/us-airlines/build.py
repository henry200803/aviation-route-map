"""Rebuild US domestic recurring-service estimates from official monthly files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "us-airlines"
OUTPUT = ROOT / "data" / "us-ontime"
RELEASE = json.loads((HERE / "release.json").read_text(encoding="utf8"))
AIRCRAFT = json.loads(
    (ROOT / "scripts/observations/release.json").read_text(encoding="utf8")
)
FIRST = date.fromisoformat(RELEASE["start"])
LAST = date.fromisoformat(RELEASE["end"])
META = {k: RELEASE[k] for k in ("start", "end", "weeks", "source", "title", "license")}
HEADER = [
    "from",
    "to",
    "airline",
    "number",
    "days",
    "type",
    "departs",
    "support",
    "arrives",
    "arrivalDay",
]
PREFIX = "https://www.transtats.bts.gov/PREZIP/On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018_"
CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
HISTORICAL = date.fromisoformat(AIRCRAFT["week"])
HISTORY_HEADER = [*HEADER, "operatingNumber"]


def verify(path: Path, digest: str) -> None:
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != digest:
            raise ValueError(
                f"Unexpected SHA-256 for {path}. Review any new release separately."
            )


def archive(work: Path, month: str, offline: bool) -> Path:
    path = work / ("market-" + month + ".zip")
    digest = RELEASE["digests"][month]
    if not path.exists():
        if offline:
            raise FileNotFoundError(path)
        staging = path.with_suffix(".part")
        with (
            urllib.request.urlopen(PREFIX + month + ".zip", timeout=120) as src,
            staging.open("wb") as out,
        ):
            shutil.copyfileobj(src, out)
        verify(staging, digest)
        staging.replace(path)
    else:
        verify(path, digest)
    return path


def inputs():
    network = json.loads(
        (ROOT / "data/network/network.json").read_text(encoding="utf8")
    )
    if network["date"] != RELEASE["networkDate"]:
        raise ValueError(
            "Review network revision before rebuilding the historical estimates"
        )
    routes = [
        (orig, dest)
        for orig, entry in network["airports"].items()
        for dest in entry["destinations"]
    ]
    carriers = json.loads(
        (ROOT / "public/data/carriers.json").read_text(encoding="utf8")
    )
    operators = {}
    for c in carriers:
        if c["iata"] and c["icao"]:
            operators.setdefault(c["iata"], c["icao"])
    return routes, operators


def fixed_offset(tz: str) -> int:
    # This historical window ends before US daylight-saving time changes.
    # Require a new calendar-aware extraction if reusing the query across DST.
    zone = ZoneInfo(tz)
    start = datetime.combine(
        FIRST - timedelta(days=1), datetime.min.time(), tzinfo=zone
    )
    offsets = {
        (start + timedelta(hours=6 * i)).utcoffset() for i in range((8 * 7 + 4) * 4)
    }
    if len(offsets) != 1 or None in offsets:
        raise ValueError(f"Offset changed for {tz} in this release")
    return int(offsets.pop().total_seconds() // 60)


def calculate(db, files: list[Path], parquet: Path, *, historical=False) -> None:
    if (
        FIRST.weekday() != 0
        or LAST - FIRST != timedelta(days=55)
        or RELEASE["weeks"] != 8
    ):
        raise ValueError("Expect exactly eight complete Monday–Sunday weeks")
    routes, operators = inputs()
    airports = json.loads(
        (ROOT / "public/data/airports.json").read_text(encoding="utf8")
    )
    db.execute("SET VARIABLE monthly_files = ?", [[str(p.resolve()) for p in files]])
    first = HISTORICAL if historical else FIRST
    last = first + timedelta(days=6) if historical else LAST
    if first.weekday() != 0 or not FIRST <= first <= last <= LAST:
        raise ValueError("Historical sample must be a full week within this archive")
    db.execute("SET VARIABLE first_day = ?", [first])
    db.execute("SET VARIABLE last_day = ?", [last])
    db.execute("SET VARIABLE parquet = ?", [str(parquet.resolve())])
    sql = (HERE / "recurrence.sql").read_text(encoding="utf-8-sig")
    raw, rest = sql.split("-- VALIDATE DATED FLIGHTS BEFORE AGGREGATION", 1)
    if historical:
        # Operational timestamps are evidence of completion. They never supply
        # the published scheduled gate times.
        raw = (
            raw.rstrip().removesuffix(";")
            + " AND WheelsOff IS NOT NULL AND WheelsOn IS NOT NULL"
        )
        rest = rest.split("-- END OF DATED HISTORY", 1)[0]
    db.execute(raw)
    n, dates, duplicate, mkt_duplicate, mismatches = db.execute("""
        SELECT count(*),count(DISTINCT day),
               count(*)-count(DISTINCT(day,orig,dest,op_id,operating_number)),
               count(*)-count(DISTINCT(day,orig,dest,number)),
               countif(isodow(day)<>dow OR operator IS NULL OR number IS NULL
                       OR operating_number IS NULL OR duration NOT BETWEEN 15 AND 1440)
        FROM raw
    """).fetchone()
    if (
        not n
        or dates != (last - first).days + 1
        or duplicate
        or mkt_duplicate
        or mismatches
    ):
        raise ValueError(
            f"BTS coverage, operating flight or calendar conflict: {n, dates, duplicate, mkt_duplicate, mismatches}"
        )
    print(
        f"{n:,} US DOT dated records. Operating flight identity and local calendar passed.",
        flush=True,
    )
    used = {
        a
        for (a,) in db.execute(
            "SELECT orig FROM raw UNION SELECT dest FROM raw"
        ).fetchall()
    }
    relevant = {a["iata"]: a["tz"] for a in airports if a["iata"] in used}
    offsets = {zone: fixed_offset(zone) for zone in set(relevant.values())}
    opcodes = {
        row[0] for row in db.execute("SELECT DISTINCT operator FROM raw").fetchall()
    }
    if opcodes - operators.keys():
        raise ValueError(f"Unknown operating carriers: {opcodes - operators.keys()}")
    db.execute("CREATE TABLE zones(iata VARCHAR,utc_minutes INTEGER)")
    db.executemany(
        "INSERT INTO zones VALUES (?,?)", [(a, offsets[z]) for a, z in relevant.items()]
    )
    db.execute("CREATE TABLE operators(iata VARCHAR,icao VARCHAR)")
    db.executemany(
        "INSERT INTO operators VALUES (?,?)",
        [(x, operators[x]) for x in sorted(opcodes)],
    )
    db.execute("SET VARIABLE pairs = ?", [[a + b for a, b in routes]])
    db.execute("""CREATE TABLE listed AS SELECT left(pair,3) AS orig,right(pair,3) AS dest
                FROM (SELECT unnest(getvariable('pairs')) AS pair)""")
    db.execute(rest)
    print(
        "Eligible departures, active pairs, known equipment, inconsistent clocks:",
        db.execute("""
        SELECT count(*),count(DISTINCT(orig,dest)),count(equipment),countif(arrival_day IS NULL) FROM history
    """).fetchone(),
    )


def export(db, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    rows = db.execute("""
        SELECT orig,dest,operator,number,
               string_agg(dow::VARCHAR,'' ORDER BY dow),type,
               string_agg(departure,'|' ORDER BY dow),
               string_agg(support::VARCHAR,'|' ORDER BY dow),
               string_agg(arrival,'|' ORDER BY dow),
               string_agg(offset_day,'|' ORDER BY dow)
        FROM estimates GROUP BY orig,dest,operator,number,type
        ORDER BY orig,dest,operator,number,type
    """)
    with (output / "weekly.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(HEADER)
        while batch := rows.fetchmany(5000):
            writer.writerows(batch)
    (output / "period.json").write_text(
        json.dumps(META, ensure_ascii=False, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )


def export_history(db, output: Path) -> None:
    """Retain only original local CRS clock pairs for the observed flight week."""
    output.mkdir(parents=True, exist_ok=True)
    rows = db.execute("""
        SELECT orig,dest,operator,number,
               string_agg(dow::VARCHAR,'' ORDER BY dow),
               coalesce(equipment,''),
               string_agg(left(dep,2)||':'||right(dep,2),'|' ORDER BY dow),
               string_agg('1','|' ORDER BY dow),
               string_agg(left(arr,2)||':'||right(arr,2),'|' ORDER BY dow),
               string_agg(arrival_day::VARCHAR,'|' ORDER BY dow),
               operator||operating_number
        FROM history WHERE arrival_day IS NOT NULL
        GROUP BY orig,dest,operator,number,equipment,operating_number
        ORDER BY orig,dest,operator,number,equipment,operating_number
    """)
    with (output / "historical.csv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HISTORY_HEADER)
        while batch := rows.fetchmany(5000):
            writer.writerows(batch)


def check(output: Path, *, historical=False) -> dict[str, int]:
    if (
        not historical
        and json.loads((output / "period.json").read_text(encoding="utf8")) != META
    ):
        raise ValueError("Period metadata mismatch")
    routes, operators = inputs()
    allowed = set(routes)
    known = set()
    pairs = set()
    seen = set()
    operating = set()
    timed = identified = strong = 0
    filename = "historical.csv" if historical else "weekly.csv"
    with (output / filename).open(encoding="utf8", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != (HISTORY_HEADER if historical else HEADER):
            raise ValueError("Unexpected header")
        for line, row in enumerate(reader, 2):
            a, b, op, num, days, equipment, dep, support, arr, offset = row[:10]
            if len(row) != (11 if historical else 10):
                raise ValueError(f"Unexpected column count at line {line}")
            if historical and not re.fullmatch(op + r"[1-9][0-9]{0,3}", row[-1]):
                raise ValueError(f"Incorrect operating number at line {line}")
            if (
                (a, b) not in allowed
                or op not in operators
                or not re.fullmatch(r"[A-Z0-9]{2}[1-9][0-9]{0,3}", num)
                or not re.fullmatch("[1-7]+", days)
                or "".join(sorted(set(days))) != days
                or (equipment and not re.fullmatch("[A-Z0-9]{3,4}", equipment))
            ):
                raise ValueError(
                    f"Invalid route, carrier, number, type or weekdays at line {line}"
                )
            pairs.add((a, b))
            known.add(op)
            for day, t0, n, t1, delta in zip(
                days,
                dep.split("|"),
                support.split("|"),
                arr.split("|"),
                offset.split("|"),
                strict=True,
            ):
                key = (a, b, num, day)
                if key in seen or not re.fullmatch("1" if historical else "[3-8]", n):
                    raise ValueError(
                        f"Duplicate or insufficient support at line {line}"
                    )
                seen.add(key)
                if historical:
                    actual_key = (a, b, row[-1], day)
                    if actual_key in operating:
                        raise ValueError(f"Duplicate operating service at line {line}")
                    operating.add(actual_key)
                if historical or t0 or t1 or delta:
                    if not (
                        CLOCK.fullmatch(t0)
                        and CLOCK.fullmatch(t1)
                        and delta in ("-1", "0", "1", "2")
                    ):
                        raise ValueError(f"Time fields at line {line}")
                    timed += 1
                identified += bool(equipment)
                strong += int(n) >= 6
    if not seen:
        raise ValueError("Empty release")
    return {
        "pairs": len(pairs),
        "operators": len(known),
        "departures": len(seen),
        "timed": timed,
        "identified": identified,
        "strong": strong,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument(
        "--parquet", type=Path, default=ROOT / ".work/observations/official.parquet"
    )
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument(
        "--historical",
        action="store_true",
        help="Only process the observation week's original CRS schedule",
    )
    parser.add_argument(
        "--check", action="store_true", help="Validate the published summaries only"
    )
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if args.check:
        print(check(args.output, historical=args.historical))
        return
    import duckdb

    args.work.mkdir(parents=True, exist_ok=True)
    verify(args.parquet, AIRCRAFT["sha256"])
    with ThreadPoolExecutor(max_workers=3) as pool:
        files = list(
            pool.map(
                lambda month: archive(args.work, month, args.offline),
                sorted(
                    {
                        f"{d.year}_{d.month}"
                        for d in (HISTORICAL, HISTORICAL + timedelta(days=6))
                    }
                )
                if args.historical
                else RELEASE["digests"],
            )
        )
    with tempfile.TemporaryDirectory(dir=args.work) as raw:
        tmp = Path(raw)
        csv_files = []
        for path in files:
            with ZipFile(path) as z:
                (member,) = [name for name in z.namelist() if name.endswith(".csv")]
                dest = tmp / (path.stem + ".csv")
                with z.open(member) as src, dest.open("wb") as out:
                    shutil.copyfileobj(src, out)
                csv_files.append(dest)
        with duckdb.connect() as db:
            db.execute("SET threads=?", [args.threads])
            calculate(db, csv_files, args.parquet, historical=args.historical)
            (export_history if args.historical else export)(db, tmp)
        summary = check(tmp, historical=args.historical)
        if summary["departures"] < 100000 or summary["pairs"] < 5000:
            raise ValueError(
                f"Unexpected coverage loss for this pinned release: {summary}"
            )
        args.output.mkdir(parents=True, exist_ok=True)
        for name in (
            ("historical.csv",) if args.historical else ("weekly.csv", "period.json")
        ):
            (tmp / name).replace(args.output / name)
        print(summary)


if __name__ == "__main__":
    main()
