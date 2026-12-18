"""Compile local, directional historical schedules without including raw provider payloads."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

if __package__:
    from .cargo_cn import exclude
    from .normalize import PASSENGER_TYPES, normalize
    from .references import equipment_hints, extract_tracks
    from .through import write_through
else:
    from cargo_cn import exclude
    from normalize import PASSENGER_TYPES, normalize
    from references import equipment_hints, extract_tracks
    from through import write_through

ROOT = Path(__file__).resolve().parents[2]


def operator_numbers():
    carriers = json.loads((ROOT / "public/data/carriers.json").read_bytes())
    prefixes = {}
    for item in carriers:
        if item["iata"] and item["icao"]:
            prefixes.setdefault(item["iata"], item["icao"])
    return prefixes


def pack_week(start: date, base: Path, source: Path, run_stats: dict):
    refs = {}
    known_carriers = defaultdict(set)
    allnumbers = defaultdict(set)
    for file in sorted((ROOT / "data/verified").glob("*/schedules.json")):
        book = json.loads(file.read_bytes())
        if abs((date.fromisoformat(book["week"]) - start).days) > 7:
            continue
        for route in book["routes"]:
            pair = route["from"] + route["to"]
            if route["complete"] and route["flights"]:
                known_carriers[pair].update(f["airline"] for f in route["flights"])
                known_carriers[pair].update(f["number"][:2] for f in route["flights"])
            for f in route["flights"]:
                if f.get("via"):
                    continue
                for d in f["days"]:
                    for num in {f["number"], f["airline"] + f["number"][2:]}:
                        allnumbers[(pair, num)].add(f["type"])
                        if f["type"]:
                            refs[pair, num, d] = f["type"]

    operator = operator_numbers()
    inferred = {}
    recurrent = defaultdict(Counter)
    near_current = start == date(2026, 12, 7)
    for src in ["estimates", "us-ontime"] if near_current else []:
        with (ROOT / f"data/{src}/weekly.csv").open(encoding="utf-8-sig") as handle:
            for r in csv.DictReader(handle):
                if not r["type"]:
                    continue
                pair = r["from"] + r["to"]
                for d, support in zip(r["days"], r["support"].split("|")):
                    recurrent[pair, r["number"]][r["type"]] += int(support)
                    if int(support) >= 5:
                        inferred[pair, r["number"], d] = r["type"]
    consensus = {
        key: next(iter(values))
        for key, values in recurrent.items()
        if len(values) == 1 and values.total() >= 12
    }
    # Only flights with a matching date and exact itinerary support same-week
    # equipment. Aircraft identities themselves do not enter the browser pack.
    tracked, tracks = extract_tracks(base)
    activated = []
    models, model_dates, cargo_hints = (
        equipment_hints(base, PASSENGER_TYPES) if near_current else ({}, [], set())
    )
    if near_current:
        for p in ("SYDMEL", "MELSYD"):
            known_carriers[p].update(["VA", "JQ", "QF"])
    weekly = defaultdict(list)
    counts = Counter()
    airports = Counter()
    pairs = Counter()
    days = Counter()
    aircraft = Counter()
    for line in source.open(encoding="utf8"):
        r = json.loads(line)
        a, b, number, al = r["from"], r["to"], r["number"], r["airline"]
        pair = a + b
        if (
            known_carriers.get(pair)
            and al not in known_carriers[pair]
            and number[:2] not in known_carriers[pair]
        ):
            counts["other_operator_on_reviewed_market"] += 1
            continue
        if exclude(al, number, a, b):
            counts["excluded_mixed_services"] += 1
            continue
        # Two unmatched outbound IKA stubs have an unknown arrival status.
        # All departures in the published winter pattern have independent
        # arrival evidence. Retain the stubs in the raw and normalized files.
        if r["evidence"] == "plan" and (pair, number, r["date"]) in {
            ("IKAPVG", "W577", "2026-12-08"),
            ("IKACAN", "W591", "2026-12-11"),
        }:
            counts["unconfirmed_off_calendar"] += 1
            continue
        # Quarantine conflicting seasonal freight-only equipment on this exact
        # service. Never use forecasts to generate a flight or change a clock.
        if (
            (pair, number) in cargo_hints
            and (pair, number) not in allnumbers
            and (pair, number, r["date"]) not in tracked
        ):
            counts["quarantined_freighter_reference"] += 1
            continue
        dep = r["departs"]
        arr = r.get("arrives", "")
        offset = r.get("arrivalDay", "")
        stamp = r["date"]
        day = str((date.fromisoformat(stamp) - start).days + 1)
        if not re.fullmatch("[1-7]", day):
            raise ValueError("Out-of-window service")
        kind = tracked.get((pair, number, stamp), r["type"])
        basis = "track" if (pair, number, stamp) in tracked else "record" if kind else ""
        if (a, b, number, stamp) in tracks:
            activated.append(tracks[a, b, number, stamp])
        if not kind and refs.get((pair, number, day)):
            kind = refs[pair, number, day]
            basis = "timetable"
        if not kind:
            n = number[2:]
            call = operator.get(al, al if len(al) == 3 else "") + n
            if n.isdigit() and (pair, call, day) in inferred:
                kind = inferred[pair, call, day]
                basis = "pattern"
            elif (pair, number, day) in inferred:
                kind = inferred[pair, number, day]
                basis = "pattern"
            elif len(allnumbers.get((pair, number), [])) == 1:
                kind = next(iter(allnumbers[pair, number]))
                if kind:
                    basis = "timetable"
        if not kind and (pair, number) in models:
            kind = models[pair, number]
            basis = "season"
        if not kind:
            # If there is no weekday-specific model, accept one unanimous
            # historical model supported by at least twelve dated sightings.
            choices = {consensus[key] for key in ((pair, number), (pair, call)) if key in consensus}
            if len(choices) == 1:
                kind = next(iter(choices))
                basis = "pattern"
        movement = r["evidence"]
        counts[movement] += 1
        days[stamp] += 1
        aircraft[basis or "unverified"] += 1
        airports[a] += 1
        pairs[pair] += 1
        weekly[a, b, al, number, dep, arr, offset, kind, basis, movement].append(day)

    output = base / "weekly.csv.gz"
    tmp = output.with_suffix(".part")
    with (
        tmp.open("wb") as file,
        gzip.GzipFile(filename="", mode="wb", fileobj=file, compresslevel=7, mtime=0) as zipped,
        io.TextIOWrapper(zipped, encoding="utf8", newline="") as lines,
    ):
        out = csv.writer(lines, lineterminator="\n")
        out.writerow(
            [
                "from",
                "to",
                "airline",
                "number",
                "departs",
                "arrives",
                "arrivalDay",
                "type",
                "basis",
                "movement",
                "days",
            ]
        )
        for key in sorted(weekly, key=lambda k: tuple(str(w) for w in k)):
            dates = "".join(sorted(weekly[key]))
            if len(set(dates)) != len(dates):
                raise ValueError("Duplicate departure day")
            out.writerow([*key, dates])
    tmp.replace(output)
    (base / "paths.json").write_text(
        json.dumps(activated, separators=(",", ":")) + "\n", encoding="utf8", newline="\n"
    )
    summary = {
        "week": str(start),
        "end": str(start + timedelta(days=6)),
        "source": "https://aviation-edge.com/historical-flight-schedules-api/",
        "title": "Aviation Edge · Historical Flight Schedules",
        "input": run_stats,
        "airports": len(airports),
        "pairs": len(pairs),
        "records": sum(days.values()),
        "dates": dict(sorted(days.items())),
        "evidence": dict(counts),
        "types": dict(aircraft),
        "equipmentReferenceDates": model_dates,
        "trackCount": len(activated),
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    summary["throughPairs"], summary["throughJourneys"] = write_through(base, start, summary["sha256"])
    (base / "period.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary), flush=True)
    print("PVG, SHA, SYD, MEL:", *[airports[k] for k in ("PVG", "SHA", "SYD", "MEL")], flush=True)
    print(
        "Market checks:",
        {p: pairs[p] for p in ("PVGLAX", "PVGCKG", "SHAPEK", "SYDMEL", "TPELAX", "LHRGRU")},
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week", type=date.fromisoformat, required=True)
    parser.add_argument("--reuse-normalized", action="store_true")
    args = parser.parse_args()
    base = ROOT / "data/aviation-edge" / str(args.week)
    source = base / "_work" / "clean.jsonl"
    audit = base / "_work" / "audit.json"
    if args.reuse_normalized:
        metrics = json.loads(audit.read_bytes())
    else:
        files = sorted((base / "raw").glob("*/*.json.gz"))
        print("Normalizing", len(files), "airport responses", flush=True)
        metrics = normalize(
            files, source, args.week, args.week + timedelta(days=6), "local", True, True
        )
        audit.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf8", newline="\n")
    # Preserve the row-level local normalization in a lossless Git-compatible
    # stream. The raw airport responses are independently versioned as well.
    with (
        source.open("rb") as src,
        (base / "normalized.jsonl.part").open("wb") as out,
        gzip.GzipFile(filename="", mode="wb", fileobj=out, compresslevel=5, mtime=0) as gz,
    ):
        shutil.copyfileobj(src, gz, 1024 * 1024)
    (base / "normalized.jsonl.part").replace(base / "normalized.jsonl.gz")
    pack_week(args.week, base, source, metrics)


if __name__ == "__main__":
    main()
