# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10,<13"]
# ///
"""Offline airport and texture registration checks. See docs/coordinates.md."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
RADIUS_M = 6_371_008.8

# IATA, ICAO, public-domain OurAirports point at the pinned revision, and an
# independent aviation reference. Both pairs are (latitude, longitude) in degrees.
# Keep references in their published precision. The two positions can differ.
CHECKPOINTS = [
    ("PVG", "ZSPD", (31.1434, 121.805), (31 + 8.7 / 60, 121 + 47.6 / 60)),
    ("SHA", "ZSSS", (31.198104, 121.33426), (31 + 11.8 / 60, 121 + 20.1 / 60)),
    ("PEK", "ZBAA", (40.077349, 116.596702), (40 + 4.4 / 60, 116 + 35.9 / 60)),
    ("PKX", "ZBAD", (39.501289, 116.413967), (39 + 30 / 60, 116 + 24 / 60)),
    ("CAN", "ZGGG", (23.392401, 113.299004), (23 + 23.6 / 60, 113 + 18.5 / 60)),
    ("SZX", "ZGSZ", (22.639474, 113.803262), (22 + 38.3 / 60, 113 + 48.7 / 60)),
    ("CTU", "ZUUU", (30.558257, 103.945966), (30 + 34.8 / 60, 103 + 56.9 / 60)),
    ("TFU", "ZUTF", (30.31252, 104.441284), (30 + 17.4 / 60, 104 + 26.6 / 60)),
    (
        "HKG",
        "VHHH",
        (22.31184, 113.914862),
        (22 + 18 / 60 + 32 / 3600, 113 + 54 / 60 + 53 / 3600),
    ),
    (
        "AKL",
        "NZAA",
        (-37.01199, 174.786331),
        (-(37 + 29 / 3600), 174 + 47 / 60 + 30 / 3600),
    ),
    (
        "EZE",
        "SAEZ",
        (-34.8222, -58.5358),
        (-(34 + 49 / 60 + 20 / 3600), -(58 + 32 / 60 + 9 / 3600)),
    ),
    ("LAX", "KLAX", (33.942501, -118.407997), (33.94249638, -118.40804861)),
]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def distance(a, b):
    """Great-circle distance in metres, sufficient for an airport-scale check."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = (
        math.sin((lat1 - lat2) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon1 - lon2) / 2) ** 2
    )
    return 2 * RADIUS_M * math.asin(min(1, math.sqrt(h)))


def pixel(lat, lon, size):
    w, h = size
    return min(w - 1, int((lon + 180) * w / 360)), min(h - 1, int((90 - lat) * h / 180))


def check_sites(airports):
    print("IATA  ICAO    Published point delta    Texture pixel (8K)")
    for code, icao, source, reference in CHECKPOINTS:
        point = airports[code]
        require(point["icao"] == icao, f"{code} should resolve to {icao}")
        coords = point["lat"], point["lon"]
        require(
            distance(source, coords) < 1,
            f"{code} moved from source. Check the input revision or datum.",
        )
        delta = distance(coords, reference)
        require(delta < 3_000, f"{code} far from aviation reference")
        print(
            f"{code:5} {icao:4} {delta:19,.0f} m       {pixel(*coords, (8192, 4096))}"
        )


def check_masks():
    # Coordinates on either side of coastlines, far enough from mixed pixels.
    # These detect swapped axes, sign errors and gross misregistration.
    inland = [
        (31.16, 121.3),
        (39.9, 116.3),
        (19.3, 110.35),
        (30, 101),
        (-34.7, -58.6),
        (34.05, -118.36),
    ]
    offshore = [
        (31.2, 122.72),
        (17.9, 110.4),
        (21.8, 114.3),
        (33.89, -118.65),
        (-37.5, 174.4),
        (0, -169),
    ]
    for name, width in [("features.png", 8192), ("features-small.png", 2048)]:
        with Image.open(PUBLIC / "geo" / name) as mask:
            require(
                mask.size == (width, width // 2), f"Unexpected dimensions in {name}"
            )
            for points, land in [(inland, True), (offshore, False)]:
                for point in points:
                    r = mask.getpixel(pixel(*point, mask.size))[0]
                    require(
                        (r >= 128) == land,
                        f"Unexpected land coverage in {name} at {point}",
                    )
            for code, _, position, _ in CHECKPOINTS:
                # Coastal airports can be smaller than one texel. Test proximity,
                # not the exact pixel value at a runway or over reclaimed land.
                x, y = pixel(*position, mask.size)
                nearby = mask.crop((x - 1, y - 1, x + 2, y + 2)).getextrema()[0][1]
                require(nearby >= 128, f"No land near {code} in {name}")


def check_satellite():
    folder = PUBLIC / "satellite"
    meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    require(meta["crs"] == "EPSG:4326", "Satellite CRS changed")
    require(
        meta["bounds"] == [-180, -90, 180, 90],
        "Expected global longitude/latitude extent",
    )
    require(meta["files"], "No imagery assets")
    for item in meta["files"]:
        filename = folder / item["file"]
        require(
            hashlib.sha256(filename.read_bytes()).hexdigest() == item["sha256"],
            f"Changed {filename}",
        )
        with Image.open(filename) as texture:
            require(
                texture.width == 2 * texture.height,
                f"Expected 2:1 ratio for {filename}",
            )
            require(
                texture.size == (item["width"], item["height"]),
                f"Invalid dimensions for {filename}",
            )


def check_source(airports, cache):
    """Optional independent join against the original CSV, including IATA supplements."""
    filename = cache / "oa_airports.csv"
    lock = json.loads(
        (ROOT / "scripts" / "airports" / "sources.json").read_text(encoding="utf-8")
    )
    digest = hashlib.sha256(filename.read_bytes()).hexdigest()
    require(
        digest == lock[filename.name]["sha256"],
        "Cache differs from the locked OurAirports version",
    )
    mapped = {item["icao"]: code for code, item in airports.items() if item["icao"]}
    found = set()
    with filename.open(encoding="utf-8-sig", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            code = row["iata_code"] or mapped.get(row["ident"])
            if code not in airports or row["type"].startswith("closed"):
                continue
            src = float(row["latitude_deg"]), float(row["longitude_deg"])
            site = airports[code]
            if distance(src, (site["lat"], site["lon"])) <= 0.1:
                found.add(code)
    require(
        len(found) == len(airports),
        f"Points need review: {sorted(airports.keys() - found)}",
    )
    cn = sum(airport["country"] == "CN" for airport in airports.values())
    print(
        f"Matched {len(found):,} current site points to raw CSV within 0.1 m ({cn} CN)."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache",
        type=Path,
        help="Also compare the full catalogue to oa_airports.csv here.",
    )
    args = parser.parse_args()
    records = json.loads(
        (PUBLIC / "data" / "airports.json").read_text(encoding="utf-8")
    )
    airports = {item["iata"]: item for item in records}
    require(len(airports) == len(records), "Duplicate IATA keys")
    for code, item in airports.items():
        require(
            -90 <= item["lat"] <= 90 and -180 <= item["lon"] <= 180,
            f"Invalid coordinate for {code}",
        )
    check_sites(airports)
    check_masks()
    check_satellite()
    if args.cache:
        check_source(airports, args.cache)
    print("Airport source controls, land masks and satellite metadata verified.")


if __name__ == "__main__":
    main()
