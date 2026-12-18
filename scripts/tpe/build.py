"""Build the 14 Dec 2026 partial TPE timetable from two open-data snapshots.

The committed week.csv contains dated Ministry of Transportation facts only.
No source website, application code or inferred airline schedules are bundled.
See docs/schedules-tdx.md for attribution and pinned upstream snapshots.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WEEK = date(2026, 12, 14)
SUNDAY = WEEK + timedelta(days=6)
SOURCE = HERE / "week.csv"
VERIFIED = ROOT / "data/verified"
OUTPUT = VERIFIED / "tdx/schedules.json"
PINS = {
    "ci": (
        "d66784cc1f7b8d5682c8e0f10fabe4ab0596b30a",
        "a05f855081d62bcb08892a7233880e0b923979648930aab1fe1cc60bf8b5241d",
    ),
    "jx": (
        "5a19bc94e93bb0d3a210c98f7852d15028846335",
        "831fca1aee7f909db7c1b9bda83172ba5a48ecffcbdb9aca5685c3b0d067c141",
    ),
}
FIELDS = ["feed", "number", "from", "to", "departs", "arrives", "start", "end", "days"]
SOURCES = {
    "tdx": ("交通部 2026 · 國際航空定期時刻表", "https://data.gov.tw/dataset/161167"),
    "license": ("Open Government Data License 1.0", "https://data.gov.tw/license"),
    "AE991": ("TPE–XMN · 2026/12", "https://flyteam.jp/en/airline_route/tpe_xmn/flight_schedule/2026/12"),
    "AE992": ("XMN–TPE · 2026/12", "https://flyteam.jp/en/airline_route/xmn_tpe/flight_schedule/2026/12"),
    "winter": ("China Airlines · Winter 2026/27 · Issue 1", "https://cms-externalcontent-prod.s3.ap-northeast-1.amazonaws.com/ci/Prepare%20for%20the%20fly/CI-timetable.pdf"),
    "oceania": ("華航 · 大洋洲航線 2026/27", "https://flybeyond.china-airlines.com/destination/oceania/expansion-travel"),
    "CI53": ("CI53 · BNE–AKL", "https://flights.china-airlines.com/en-au/flights-from-brisbane-to-auckland"),
    "CI54": ("CI54 · AKL–BNE", "https://flights.china-airlines.com/en-nz/flights-from-auckland-to-brisbane"),
    "CI54-check": ("CI54 · 2026-12-15", "https://www.flightstats.com/v2/flight-tracker/CI/54?date=15&flightId=1425138574&month=12&year=2026"),
}
for code, (revision, _) in PINS.items():
    SOURCES[code] = (
        f"TDX · {code.upper()} · 2026-11-04 · ctyangthu",
        f"https://github.com/ctyangthu/{code}-live/blob/{revision}/data/tdx-snapshot.json",
    )

# Reviewed for these two operator-specific schedules only. Long marketing
# codes appear without an operator in much of the TDX output. Only retain
# the longer flight numbers that were checked independently for the season.
LONG_OPERATING = {"CI2130", "CI2131", "CI7915", "CI7916", "JX1751", "JX1752", "JX3201"}

# Cross-check the published carrier pairs against China Airlines' Winter
# 2026/27 Issue 1, printed pp. 04–19. The numbers in this translation table
# are verified for these exact TDX records, never applied to other seasons.
OPERATING = {
    "AE5001": "MU5002", "AE5002": "MU5001", "AE5003": "MU2010", "AE5004": "MU2009",
    "AE5007": "MU2982", "AE5008": "MU2981", "AE5100": "MF887", "AE5101": "MF888",
    "AE5108": "MF879", "AE5109": "MF880", "AE5993": "CZ3024", "AE5994": "CZ3023",
    "CI8009": "MU2042", "CI8010": "MU2041", "CI8011": "MU2088", "CI8012": "MU2087",
    "CI8340": "JL8670", "CI8341": "JL8671", "CI8521": "CZ3098", "CI8522": "CZ3097",
    "CI8527": "CZ3088", "CI8528": "CZ3087", "CI8541": "CZ3016", "CI8542": "CZ3015",
    "CI9064": "KE2026", "CI9065": "KE2025", "CI9066": "KE2030", "CI9067": "KE2029",
    "CI9122": "VN578", "CI9123": "VN579", "CI9387": "KL808", "CI9388": "KL807",
    "CI9424": "MH366", "CI9425": "MH367", "CI9503": "BI451", "CI9504": "BI452",
    "CI9570": "VN570", "CI9571": "VN571", "CI9697": "KE2085", "CI9698": "KE2086",
    "CI9800": "PR894", "CI9801": "PR895", "CI9806": "PR890", "CI9807": "PR891",
    "CI9902": "JL802", "CI9909": "JL809",
}

# Only a single published type is keyed to a flight here. Multi-type entries
# are unknown unless every option has the same body category.
EQUIPMENT_GROUPS = {
    "A21N": (
        "CI106 CI107 CI2130 CI2131 CI170 CI171 CI370 CI371 CI112 CI113 CI278 CI279 CI178 CI179 "
        "CI128 CI129 CI394 CI395 CI194 CI195 CI118 CI119 CI122 CI123 CI186 CI187 CI188 CI189 "
        "CI833 CI834 CI835 CI836 CI837 CI838 CI851 CI852 CI731 CI732 CI763 CI764 CI787 CI788 "
        "CI789 CI790 CI27 CI28 CI29 CI30 CI705 CI706 CI511 CI512 CI517 CI518 CI551 CI552 MF887 MF888"
    ),
    "A359": (
        "CI100 CI101 CI831 CI832 CI721 CI722 CI753 CI754 CI761 CI762 CI53 CI54 CI57 CI58 "
        "CI61 CI62 CI73 CI74 CI81 CI82 CI63 CI64 CI75 CI76"
    ),
    "A333": "CI172 CI173 CI110 CI111 CI771 CI772 CI701 CI702 CI527 CI528 CZ3087 CZ3088 KE2029 KE2030",
    "B77W": "CI130 CI131 CI31 CI32 CZ3097 CZ3098",
    "B738": "MF879 MF880 CZ3023 CZ3024 MU2087 MU2088 JL8670 JL8671 CZ3015 CZ3016",
    "A319": "MU2981 MU2982",
    "A320": "MU5001 MU5002 MU2009 MU2010 KE2085 KE2086",
    "A321": "MU2041 MU2042 VN578 VN579 VN570 VN571",
    "B78X": "KE2025 KE2026",
    "B772": "KL807 KL808",
    "A20N": "BI451 BI452",
}
EQUIPMENT = {n: typ for typ, numbers in EQUIPMENT_GROUPS.items() for n in numbers.split()}
BODY = {
    **{f"CI{i}": "wide" for i in (51, 52, 67, 68, 781, 782, 783, 784)},
    **{f"CI{i}": "narrow" for i in (793, 794, 7915, 7916, 861, 862)},
}


def in_scope(number: str, origin: str, dest: str) -> bool:
    if "TPE" not in (origin, dest) or origin == dest or "UKB" in (origin, dest):
        return False
    if number in OPERATING:
        return True
    if number.startswith("AE"):
        return number in {"AE991", "AE992"} and "XMN" in {origin, dest}
    return bool(re.fullmatch(r"(?:CI|JX)[1-9]\d{0,2}", number)) or number in LONG_OPERATING


def extract(snapshot_dir: Path) -> str:
    """Take the reviewed week, with the upstream file identity pinned."""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)
    for feed, (_, expected) in PINS.items():
        raw = (snapshot_dir / f"{feed}.json").read_bytes().replace(b"\r\n", b"\n").strip()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"{feed} snapshot changed. Review dated overrides before updating.")
        payload = json.loads(raw)
        if payload["fetched"] != "2026-11-04":
            raise ValueError("Unexpected TDX edition")
        for record in payload["rows"]:
            row = dict(zip(payload["fields"], record, strict=True))
            if row.get("op") or not in_scope(row["no"], row["o"], row["d"]):
                continue
            if row["start"] > SUNDAY.isoformat() or row["end"] < WEEK.isoformat():
                continue
            writer.writerow([feed, row["no"], row["o"], row["d"], row["dep"], row["arr"],
                             row["start"], row["end"], row["days"]])
    return output.getvalue()


def protected_pairs() -> set[tuple[str, str]]:
    """Give preference to independently reviewed market-level schedules."""
    covered = set()
    for path in VERIFIED.glob("*/schedules.json"):
        if path == OUTPUT:
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if data["week"] == WEEK.isoformat():
            covered.update((r["from"], r["to"]) for r in data["routes"])
    return covered


def parse_clock(value: str) -> tuple[str, int]:
    match = re.fullmatch(r"((?:[01]\d|2[0-3]):[0-5]\d)([+-][12])?", value)
    if not match:
        raise ValueError(f"Unrecognised TDX clock {value}")
    return match[1], int(match[2] or 0)


def active_days(row: dict[str, str]) -> str:
    first, last = date.fromisoformat(row["start"]), date.fromisoformat(row["end"])
    mask = row["days"]
    if first > last or not re.fullmatch(r"[1-7]+", mask) or mask != "".join(sorted(set(mask))):
        raise ValueError(f"Bad calendar {first} {last} {mask!r} for {row.get('number', 'service')}")
    return "".join(day for day in mask if first <= WEEK + timedelta(days=int(day) - 1) <= last)


def build(rows, blocked: set[tuple[str, str]]):
    grouped = defaultdict(lambda: defaultdict(set))
    sources = defaultdict(set)
    stats = Counter()
    seen = {}
    for row in rows:
        published = row["number"]
        number = OPERATING.get(published, published)
        pair = row["from"], row["to"]
        if not in_scope(published, *pair):
            raise ValueError(f"Unexpected marketing, charter or extra service {published}")
        if pair in blocked:
            continue
        departs, dep_day = parse_clock(row["departs"])
        arrives, arr_day = parse_clock(row["arrives"])
        if dep_day != 0:
            raise ValueError("Weekdays must be relative to local departure")
        for day in active_days(row):
            airline, equipment = number[:2], EQUIPMENT.get(number, "")
            if row["feed"] == "ci":
                sources[pair].add("winter")
            if number in {"CI53", "CI54"}:
                sources[pair].add("oceania")
            if number == "CI54":
                # 21:25 is the inbound arrival in Brisbane, not takeoff.
                departs = "23:10"
                sources[pair].add("CI54-check")
            if number in ("AE991", "AE992"):
                # Individual December schedules correct a stale 08:40
                # departure in the November archive and confirm CI wet leases.
                airline = "CI"
                if number == "AE991":
                    departs = "08:30"
                equipment = "A333" if day in "146" else "A21N"
                sources[pair].add(number)
            key = (pair, number, day)
            departure = (airline, number, equipment, departs, arrives, arr_day)
            if key in seen:
                if seen[key] != departure:
                    raise ValueError(f"Conflicting records for {key}")
                continue
            seen[key] = departure
            grouped[pair][departure].add(day)
            sources[pair].add(row["feed"])
            stats["outbound" if pair[0] == "TPE" else "inbound"] += 1
            stats[airline] += 1
    routes = []
    for (origin, dest), entries in sorted(grouped.items()):
        flights = []
        for (carrier, number, aircraft, dep, arr, change), days in entries.items():
            flight = {
                "airline": carrier, "number": number, "type": aircraft, "days": "".join(sorted(days)),
                "departs": dep, "arrives": arr, "arrivalDay": change,
            }
            if number in BODY and not aircraft:
                flight["body"] = BODY[number]
            flights.append(flight)
        flights.sort(key=lambda flight: (flight["departs"], flight["number"], flight["days"]))
        routes.append({
            "from": origin, "to": dest, "complete": False,
            "sources": ["tdx", *sorted(sources[origin, dest]), "license"], "flights": flights,
        })
    # Both coupons are sold individually. A through itinerary uses the same
    # first departure as its first sector, so it does not add a physical flight.
    if {("TPE", "BNE"), ("BNE", "TPE")} <= set(grouped):
        for origin, dest, number, days, dep, arr, offset, via in [
            ("BNE", "AKL", "CI53", "24567", "12:55", "19:10", 0, []),
            ("AKL", "BNE", "CI54", "24567", "20:50", "21:25", 0, []),
            ("TPE", "AKL", "CI53", "13456", "23:55", "19:10", 1, ["BNE"]),
            ("AKL", "TPE", "CI54", "24567", "20:50", "05:45", 1, ["BNE"]),
        ]:
            if (origin, dest) in blocked:
                continue
            flight = {
                "airline": "CI", "number": number, "type": "A359", "days": days,
                "departs": dep, "arrives": arr, "arrivalDay": offset,
            }
            if via:
                flight["via"] = via
            routes.append({
                "from": origin, "to": dest, "complete": False,
                "sources": ["winter", "oceania", number], "flights": [flight],
            })
            stats["through" if via else "transTasman"] += len(days)
    routes.sort(key=lambda route: (route["from"], route["to"]))
    used = {ref for route in routes for ref in route["sources"]}
    refs = {key: {"title": SOURCES[key][0], "url": SOURCES[key][1]} for key in sorted(used)}
    return {"week": WEEK.isoformat(), "sources": refs, "routes": routes}, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check output without writing")
    parser.add_argument("--snapshot-dir", type=Path, help="Also re-extract the week from ci.json and jx.json")
    args = parser.parse_args()
    if args.snapshot_dir:
        extracted = extract(args.snapshot_dir)
        if args.check:
            if SOURCE.read_text(encoding="utf8") != extracted:
                raise SystemExit("Week differs from archived TDX rows")
        else:
            SOURCE.write_text(extracted, encoding="utf8", newline="\n")
    with SOURCE.open(encoding="utf8", newline="") as file:
        table, stats = build(csv.DictReader(file), protected_pairs())
    if args.check:
        if table != json.loads(OUTPUT.read_text(encoding="utf8")):
            raise SystemExit("Stored TDX data differs from dated sources or market coverage")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(table, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
    print(f"{len(table['routes'])} partial directed pairs, {dict(stats)}")


if __name__ == "__main__":
    main()
