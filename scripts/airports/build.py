"""Rebuild airport records and optional runway layouts with Python 3.10+."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_OUTPUT = ROOT / "public/data/airports.json"
DEFAULT_CACHE = ROOT / ".work/airports"

# Map anchors keep all inhabited continents visible at the smallest scale.
# The display priority is independent of an aerodrome's certified capabilities.
# fmt: off
WORLD_HUBS = {
    "ADD", "AKL", "AMS", "ATL", "BKK", "BOG", "BOM", "CAI", "CAN",
    "CDG", "CGK", "DEL", "DEN", "DFW", "DOH", "DXB", "EZE", "FRA",
    "GRU", "HKG", "HND", "ICN", "IST", "JFK", "JNB", "KUL", "LAX",
    "LHR", "LIM", "MAD", "MEX", "MIA", "NBO", "ORD", "PEK", "PVG",
    "SCL", "SEA", "SFO", "SIN", "SVO", "SYD", "TFU", "YVR", "YYZ",
}
# Supplemental coverage from CAAC, CAA Taiwan and ANAC, respectively.
OTHER_AIRPORTS = {
    "AHJ", "EJN",
    "CMJ", "GNI", "WOT",
    "AIR", "ARX", "BAT", "BNU", "BPG", "CCM", "CFC", "CIZ", "DIQ",
    "DTI", "FRC", "GNM", "IAL", "JAW", "JCB", "JDR", "JPO", "LHN",
    "MBZ", "MEU", "MXQ", "OIA", "PIN", "POJ", "QGP", "SQX", "TEC",
    "TFL", "VAG",
}
# fmt: on
ICAO_SUPPLEMENT = {
    "TEC": "SSVL",
    "BAT": "SNBA",
    "JAW": "SNAB",
    "MXQ": "SNCL",
    "LHN": "SNLN",
    "IAL": "SNSS",
    "JPO": "SNTS",
    "ORZ": "MZAM",  # Belize AIP AD 1.3, see the ORZ row of runways.csv.
}
EXCLUDED = {"DAX"}  # Dazhou moved to DZH in 2022.


def fetch(cache: Path, offline: bool) -> None:
    """Check downloads before parsing, even when the local cache is reused."""
    cache.mkdir(parents=True, exist_ok=True)
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    for filename, lock in sources.items():
        target = cache / filename
        if (
            target.is_file()
            and hashlib.sha256(target.read_bytes()).hexdigest() == lock["sha256"]
        ):
            continue
        if offline:
            raise ValueError(f"Missing or changed input in offline mode: {target}")
        request = urllib.request.Request(
            lock["url"], headers={"User-Agent": "AviationRouteMap/1.0"}
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    contents = response.read()
                break
            except (OSError, urllib.error.URLError):
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
        if hashlib.sha256(contents).hexdigest() != lock["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {lock['url']}")
        target.write_bytes(contents)


def csv_rows(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        yield from csv.DictReader(stream)


def zipped_rows(archive: ZipFile, entry: str):
    with (
        archive.open(entry) as raw,
        io.TextIOWrapper(raw, newline="", encoding="utf-8-sig") as stream,
    ):
        yield from csv.DictReader(stream)


def index_by_iata(rows):
    result = {}
    for row in rows:
        for code in row["iata"].split():
            if code in result:
                raise ValueError(f"Duplicate local entry for {code}")
            result[code] = row
    return result


def metres(feet: str) -> int | None:
    return round(float(feet) * 0.3048) if feet else None


def runway_number(end: str) -> str:
    match = re.fullmatch(r"(\d{1,2})([RCLW]?)", end.strip().upper())
    if not match or not 1 <= int(match[1]) <= 36:
        return ""
    return match[1].zfill(2) + match[2]


def runway_pair(low: str, high: str) -> str:
    """Keep a length even if the two identifiers are missing or inconsistent."""
    left, right = runway_number(low), runway_number(high)
    if not left or not right or abs(int(left[:2]) - int(right[:2])) != 18:
        return ""
    if left[2:].translate(str.maketrans("LR", "RL")) != right[2:]:
        return ""
    return f"{left}/{right}"


def runway(ends: str, length: int, width: int | None, surface: str) -> dict:
    return {"ends": ends, "length": length, "width": width, "surface": surface}


def ourairports_runways(cache: Path, records: dict) -> dict:
    ids = {row["id"]: code for code, row in records.items()}
    result = defaultdict(list)
    for row in csv_rows(cache / "oa_runways.csv"):
        code = ids.get(row["airport_ref"])
        if not code or row["closed"] != "0":
            continue
        le, he = row["le_ident"], row["he_ident"]
        if le.upper().startswith("H") or he.upper().startswith("H"):
            continue  # Helipads are not runways.
        length = metres(row["length_ft"])
        if not length or length < 100:  # E.g. erroneous 2 ft entry at PNA.
            continue
        ends = runway_pair(le, he)
        strip = runway(
            ends, length, metres(row["width_ft"]) or None, row["surface"].strip()
        )
        if strip not in result[code]:
            result[code].append(strip)
    return result


def apply_reviewed_runways(records: dict, runways: dict) -> None:
    """Each reviewed airport replaces its complete physical runway inventory."""
    reviewed = defaultdict(list)
    for row in csv_rows(HERE / "runways.csv"):
        code = row["iata"]
        if code not in records or not row["source"].startswith("https://"):
            raise ValueError(f"Invalid runway source for {code}")
        if row["ends"] and row["ends"] != runway_pair(*row["ends"].split("/")):
            raise ValueError(f"Invalid reviewed runway pair for {code}: {row['ends']}")
        reviewed[code].append(
            runway(
                row["ends"],
                int(row["length"]),
                int(row["width"]) if row["width"] else None,
                row["surface"],
            )
        )
    runways.update(reviewed)


def near(row: dict, lat: str, lon: str) -> bool:
    return (
        abs(float(row["latitude_deg"]) - float(lat)) < 0.25
        and abs(float(row["longitude_deg"]) - float(lon)) < 0.25
    )


def apply_faa(cache: Path, records: dict, runways: dict) -> tuple[int, dict]:
    """Join physical sites using ICAO/FAA identifiers and a coordinate check."""
    by_icao = {r["icao_code"]: code for code, r in records.items() if r["icao_code"]}
    by_local = {
        r["local_code"]: code
        for code, r in records.items()
        if r["local_code"] and r["iso_country"] in {"US", "PR", "VI", "GU", "AS", "MP"}
    }
    sites = {}
    strips = defaultdict(list)
    with ZipFile(cache / "faa_airports.zip") as archive:
        for site in zipped_rows(archive, "APT_BASE.csv"):
            code = by_icao.get(site["ICAO_ID"]) or by_local.get(site["ARPT_ID"])
            if not code or site["ARPT_STATUS"] != "O":
                continue
            row = records[code]
            if not near(row, site["LAT_DECIMAL"], site["LONG_DECIMAL"]):
                continue
            sites[site["SITE_NO"], site["SITE_TYPE_CODE"]] = code
            row["elevation_ft"] = site["ELEV"] or row["elevation_ft"]
            row["icao_code"] = site["ICAO_ID"] or row["icao_code"]
        for row in zipped_rows(archive, "APT_RWY.csv"):
            code = sites.get((row["SITE_NO"], row["SITE_TYPE_CODE"]))
            if not code:
                continue
            ends = row["RWY_ID"]
            length = metres(row["RWY_LEN"])
            if not length or length <= 0 or ends.startswith("H") or "/" not in ends:
                continue
            strips[code].append(
                runway(
                    ends,
                    length,
                    metres(row["RWY_WIDTH"]) or None,
                    row["SURFACE_TYPE_CODE"],
                )
            )
    runways.update(strips)
    return len(strips), sites


def local_displacement(a: tuple, b: tuple) -> tuple[float, float]:
    """Approximate east and north distances in metres at airfield scale."""
    lat = math.radians((a[1] + b[1]) / 2)
    # WGS 84 prime vertical and meridian radii at the segment midpoint.
    semimajor = 6_378_137
    e2 = 0.00669437999014
    scale = 1 - e2 * math.sin(lat) ** 2
    normal = semimajor / math.sqrt(scale)
    meridian = normal * (1 - e2) / scale
    lon_delta = (b[0] - a[0] + 180) % 360 - 180
    return (
        math.radians(lon_delta) * normal * math.cos(lat),
        math.radians(b[1] - a[1]) * meridian,
    )


def valid_endpoints(
    airport: dict, strip: dict, a: tuple, b: tuple, heading: str
) -> bool:
    """Filter doubtful source points. Never extrapolate a missing endpoint."""
    site = (airport["lon"], airport["lat"])
    for point in (a, b):
        if not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90):
            return False
        if math.hypot(*local_displacement(site, point)) > 8000:
            return False
    east, north = local_displacement(a, b)
    length = strip["length"]
    if abs(math.hypot(east, north) - length) > min(100, max(8, 0.03 * length)):
        return False
    if heading:
        bearing = math.degrees(math.atan2(east, north))
        if abs((bearing - float(heading) + 180) % 360 - 180) > 5:
            return False
    return True


def runway_geometry(
    cache: Path, records: dict, airports: list, faa_sites: dict
) -> dict:
    # Match by physical site and both runway designators. Each candidate is
    # complete within one source, so an FAA endpoint never joins an OA endpoint.
    by_site = {row["id"]: code for code, row in records.items()}
    candidates = defaultdict(list)
    for row in csv_rows(cache / "oa_runways.csv"):
        code = by_site.get(row["airport_ref"])
        ends = runway_pair(row["le_ident"], row["he_ident"])
        if not code or not ends or row["closed"] != "0":
            continue
        coords = (
            row["le_longitude_deg"],
            row["le_latitude_deg"],
            row["he_longitude_deg"],
            row["he_latitude_deg"],
        )
        if all(coords):
            lo, la, hi, ha = map(float, coords)
            candidates[code, ends].append(((lo, la), (hi, ha), row["le_heading_degT"]))

    by_runway = defaultdict(dict)
    with ZipFile(cache / "faa_airports.zip") as archive:
        for row in zipped_rows(archive, "APT_RWY_END.csv"):
            site = row["SITE_NO"], row["SITE_TYPE_CODE"]
            if (
                site not in faa_sites
                or not row["LAT_DECIMAL"]
                or not row["LONG_DECIMAL"]
            ):
                continue
            # FAA publishes the physical ends and displaced thresholds separately.
            point = (float(row["LONG_DECIMAL"]), float(row["LAT_DECIMAL"]))
            by_runway[site, row["RWY_ID"]][row["RWY_END_ID"]] = (
                point,
                row["TRUE_ALIGNMENT"],
            )
    for (site, ends), points in by_runway.items():
        if ends.count("/") != 1:
            continue
        low, high = ends.split("/")
        if low in points and high in points:
            a, heading = points[low]
            b, _ = points[high]
            candidates[faa_sites[site], ends].insert(0, (a, b, heading))

    reviewed = set()
    for row in csv_rows(HERE / "endpoints.csv"):
        key = row["iata"], row["ends"]
        if key in reviewed or not row["source"].startswith("https://"):
            raise ValueError(f"Invalid or duplicate endpoint source for {key}")
        a, b = [(float(row[f"lon{k}"]), float(row[f"lat{k}"])) for k in ("A", "B")]
        candidates[key] = [(a, b, row["trueBearing"])]
        reviewed.add(key)

    layouts = {}
    for airport in airports:
        code = airport["iata"]
        strips = []
        for strip in airport["runways"]:
            ends = strip["ends"]
            if not ends or "WATER" in strip["surface"].upper():
                continue
            for a, b, heading in candidates.get((code, ends), []):
                if valid_endpoints(airport, strip, a, b, heading):
                    reviewed.discard((code, ends))
                    strips.append(
                        {
                            "ends": ends,
                            "a": [round(v, 7) for v in a],
                            "b": [round(v, 7) for v in b],
                        }
                    )
                    break
        if strips:
            layouts[code] = strips
    if reviewed:
        raise ValueError(
            f"Reviewed runway endpoints no longer match: {sorted(reviewed)}"
        )
    return layouts


def timezones(cache: Path, records: dict) -> dict:
    by_icao, by_iata = {}, {}
    by_country = defaultdict(set)
    for r in csv_rows(cache / "adt_airports.csv"):
        if not r["tz"]:
            continue
        by_country[r["country"]].add(r["tz"])
        if r["icao"]:
            by_icao[r["icao"]] = r
        if r["iata"]:
            by_iata[r["iata"]] = r
    overrides = index_by_iata(csv_rows(HERE / "timezones.csv"))
    result = {}
    for code, row in records.items():
        candidates = (by_icao.get(row["icao_code"]), by_iata.get(code))
        match = next(
            (r for r in candidates if r and near(row, r["lat"], r["lon"])), None
        )
        country_zones = by_country[row["iso_country"]]
        if code in overrides:
            result[code] = overrides[code]["tz"]
        elif match:
            result[code] = match["tz"]
        elif len(country_zones) == 1:
            result[code] = next(iter(country_zones))
    missing = sorted(records.keys() - result.keys())
    if missing:
        raise ValueError(f"Review time zones in timezones.csv for {missing}")
    return result


def display_rank(code: str, traffic: dict) -> int:
    if code not in traffic:
        return 5
    if code in WORLD_HUBS:
        return 1
    row = traffic[code]
    departures = int(row["weekly_departures"])
    destinations = int(row["nonstop_destinations"])
    for rank, flights, airports in [(2, 1000, 85), (3, 200, 30), (4, 28, 7)]:
        if departures >= flights or destinations >= airports:
            return rank
    return 5


def select_airports(cache: Path, traffic: dict) -> dict:
    records = {}
    forced = {traffic[c]["icao"]: c for c in ("IQR", "PXN") if c in traffic}
    for row in csv_rows(cache / "oa_airports.csv"):
        code = row["iata_code"] or forced.get(row["ident"])
        if not code or code in EXCLUDED:
            continue
        scheduled = row["type"] in {"small_airport", "medium_airport", "large_airport"}
        scheduled = scheduled and row["scheduled_service"] == "yes"
        if not (scheduled or code in traffic or code in OTHER_AIRPORTS):
            continue
        if (
            not re.fullmatch(r"[A-Z]{3}", code)
            or code in records
            or row["type"] in {"closed", "closed_airport"}
        ):
            raise ValueError(f"Check airport identifier {code}")
        if code in traffic:
            t = traffic[code]
            if code != "HET" and not near(row, t["latitude"], t["longitude"]):
                raise ValueError(f"Check WFW/OurAirports location for {code}")
            row["icao_code"] = row["icao_code"] or t["icao"]
        if code in ICAO_SUPPLEMENT:
            if row["gps_code"] != ICAO_SUPPLEMENT[code]:
                raise ValueError(f"Check airport code for {code}")
            row["icao_code"] = ICAO_SUPPLEMENT[code]
        records[code] = row
    missing = sorted((traffic.keys() | OTHER_AIRPORTS) - records.keys())
    if missing:
        raise ValueError(f"Unmatched airports: {missing}")
    return records


def build(cache: Path, network: Path) -> tuple[list, dict]:
    with ZipFile(network) as archive:
        traffic = index_by_iata(zipped_rows(archive, "airports.csv"))
    # One aerodrome appears under both the Basel and Mulhouse tickets.
    if "MLH" in traffic:
        mlh = traffic.pop("MLH")
        bsl = traffic["BSL"]
        if mlh["icao"] != bsl["icao"]:
            raise ValueError("Check MLH/BSL consolidation")
        bsl["weekly_departures"] = str(
            int(mlh["weekly_departures"]) + int(bsl["weekly_departures"])
        )
    records = select_airports(cache, traffic)
    runways = ourairports_runways(cache, records)
    faa_count, faa_sites = apply_faa(cache, records, runways)
    apply_reviewed_runways(records, runways)
    zones = timezones(cache, records)
    metro = index_by_iata(csv_rows(HERE / "metros.csv"))
    labels = index_by_iata(csv_rows(HERE / "labels.csv"))
    elevations = index_by_iata(csv_rows(HERE / "elevations.csv"))
    if extra := (metro.keys() | elevations.keys()) - records.keys():
        raise ValueError(
            f"Check airport overrides for unknown airports {sorted(extra)}"
        )
    for code, adjustment in elevations.items():
        if not adjustment["source"].startswith("https://"):
            raise ValueError(f"Review elevation source for {code}")
    city_codes = {
        r["Airport Code"]: r["City Code"] for r in csv_rows(cache / "adt_macs.csv")
    }
    output = []
    for code, record in sorted(records.items()):
        loc = labels.get(code, {})
        group = metro.get(code, {})
        country = record["iso_country"]
        city_id = group.get("cityId", f"{country}-{code}")
        if not re.fullmatch(r"[A-Z]{2}-[A-Z]{3}", city_id) or city_id[:2] != country:
            raise ValueError(f"Invalid country in group {city_id} for {code}")
        name = " ".join((loc.get("name") or record["name"]).split())
        city = group.get("city") or loc.get("city") or record["municipality"] or name
        city_code = group.get("cityCode") or city_codes.get(code)
        item = {
            "iata": code,
            "icao": record["icao_code"],
            "name": name,
            "nameZh": loc.get("nameZh") or name,
            "city": city,
            "cityZh": group.get("cityZh") or loc.get("cityZh") or city,
            "cityId": city_id,
            "country": country,
            "lat": round(float(record["latitude_deg"]), 6),
            "lon": round(float(record["longitude_deg"]), 6),
            "elevation": int(elevations[code]["elevation"])
            if code in elevations
            else metres(record["elevation_ft"]),
            "tz": zones[code],
            "rank": display_rank(code, traffic),
            "runways": sorted(runways[code], key=lambda r: (r["ends"], -r["length"])),
        }
        if city_code:
            item["cityCode"] = city_code
        if loc.get("aliases"):
            item["aliases"] = loc["aliases"].split("|")
        output.append(item)
    print(
        f"{len(traffic)} network airports / {len(records)} total / {faa_count} FAA runway sets"
    )
    print("Map ranks:", sorted(Counter(row["rank"] for row in output).items()))
    layouts = runway_geometry(cache, records, output, faa_sites)
    print(
        f"{sum(map(len, layouts.values()))} endpoint pairs at {len(layouts)} airports"
    )
    return output, layouts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--network", type=Path, help="WhatFliesWhere snapshot zip")
    parser.add_argument(
        "--offline", action="store_true", help="Only use SHA-256-verified cached files"
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--geometry-output",
        type=Path,
        help="Defaults to runway-geometry.json beside --output",
    )
    parser.add_argument(
        "--check", action="store_true", help="Fail if a rebuild would change the output"
    )
    args = parser.parse_args()
    network = args.network or max(
        (ROOT / "data/network").glob("whatflieswhere-????-??-??.zip")
    )
    fetch(args.cache, args.offline)
    rows, layouts = build(args.cache, network)
    geo = args.geometry_output or args.output.with_name("runway-geometry.json")
    if geo.resolve() == args.output.resolve():
        parser.error("Use different files for the airport and geometry outputs.")
    for path, data in ((args.output, rows), (geo, layouts)):
        blob = (
            json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            + "\n"
        )
        if args.check:
            if path.read_text(encoding="utf-8") != blob:
                raise SystemExit(f"Stale airport snapshot: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(blob.encode("utf-8"))


if __name__ == "__main__":
    main()
