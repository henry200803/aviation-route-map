# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "aggdraw==1.5.0",
#   "opencc-python-reimplemented==0.1.7",
#   "pillow==13.0.0",
#   "pyshp==3.2.0",
#   "shapely==2.2.0",
# ]
# ///
"""Rebuild the offline basemap from versioned Natural Earth archives."""

import argparse
import concurrent.futures
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path
from urllib.request import urlopen

import shapefile
import shapely as shp
from opencc import OpenCC
from raster import SIZES, check_texture, write_textures
from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".work" / "geography" / "cache"
OUT = ROOT / "public" / "geo"
MANIFEST = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
WGS84_MAP = shp.box(-180, -90, 180, 90)
ZH = OpenCC("t2s")

# Short labels are more legible between airport markers.
COUNTRY_NAMES = {
    "AE": ("UAE", "阿联酋"),
    "CD": ("DR Congo", "刚果（金）"),
    "CG": ("Congo", "刚果（布）"),
    "CN": ("China", "中国"),
    "CZ": ("Czechia", "捷克"),
    "DO": ("Dominican Republic", "多米尼加共和国"),
    "GB": ("United Kingdom", "英国"),
    "KP": ("North Korea", "朝鲜"),
    "KR": ("South Korea", "韩国"),
    "MN": ("Mongolia", "蒙古"),
    "MO": ("Macao", "澳门"),
    "TR": ("Türkiye", "土耳其"),
    "TW": ("Taiwan", "台湾"),
    "US": ("United States", "美国"),
}
# Cartographic anchors keep the large ocean names away from land and the seam.
OCEANS = {
    "arctic ocean": ("Arctic Ocean", "北冰洋", 45, 81),
    "southern ocean": ("Southern Ocean", "南大洋", 61, -60),
    "north atlantic ocean": ("North Atlantic Ocean", "北大西洋", -38, 32),
    "south atlantic ocean": ("South Atlantic Ocean", "南大西洋", -16, -26),
    "indian ocean": ("Indian Ocean", "印度洋", 79, -18),
    "north pacific ocean": ("North Pacific Ocean", "北太平洋", 172, 28),
    "south pacific ocean": ("South Pacific Ocean", "南太平洋", -143, -29),
}


def archive(name):
    return CACHE / f"ne_10m_{name}.zip"


def download(name, offline):
    spec = MANIFEST[name]
    path = archive(name)
    url = f"https://naturalearth.s3.amazonaws.com/{spec['version']}/10m_{spec['group']}/{path.name}"
    if path.exists():
        data = path.read_bytes()
    elif offline:
        raise FileNotFoundError(f"Missing cached archive {path}")
    else:
        print(f"Downloading {url}")
        with urlopen(url, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError(
            f"Unexpected SHA-256 for {path}. Inspect the file before rebuilding."
        )
    if not path.exists():
        path.write_bytes(data)


def records(name):
    with shapefile.Reader(str(archive(name))) as reader:
        for row in reader.iterShapeRecords():
            if row.shape.shapeType:
                yield {k.lower(): v for k, v in row.record.as_dict().items()}, row.shape


def feature(geometry, kind, rank, **properties):
    return {
        "type": "Feature",
        "properties": {"kind": kind, "rank": rank, **properties},
        "geometry": geometry,
    }


def label(kind, rank, name, zh, x, y, iso2=""):
    point = {"type": "Point", "coordinates": [round(x, 3), round(y, 3)]}
    return feature(point, kind, rank, name=name, nameZh=ZH.convert(zh), iso2=iso2)


def labels():
    # The data uses the same two-letter code for some outlying territories.
    seen = set()
    for r, _ in sorted(
        records("admin_0_countries"), key=lambda row: row[0]["min_label"]
    ):
        code = r["iso_a2_eh"]
        if len(code) != 2 or code in seen:
            continue
        seen.add(code)
        name, zh = COUNTRY_NAMES.get(code, (r["name_en"], r["name_zh"]))
        rank = min(6, max(1, math.floor(r["min_label"])))
        if code in {"US", "RU", "CN", "BR", "AU", "CA", "IN"}:
            rank = 0
        elif r["labelrank"] >= 5:
            rank = max(rank, 4)
        # Natural Earth's RU point favours its European part. Center the label
        # over the country for an Asia-facing hemisphere view.
        anchor = (92.4, 61.4) if code == "RU" else (r["label_x"], r["label_y"])
        yield label("country", rank, name, zh, *anchor, code)

    seen = set()
    for r, geom in records("populated_places"):
        key = r["wikidataid"]
        if (
            not key
            or key in seen
            or r["featurecla"]
            in {
                "Historic place",
                "Scientific station",
                "Meteorological Station",
            }
        ):
            continue
        if not r["adm0cap"] and r["pop_max"] < 300_000 and r["min_zoom"] > 5:
            continue
        seen.add(key)
        code = {"KOS": "XK", "SOL": "SO"}.get(r["adm0_a3"], r["iso_a2"])
        rank = max(4, min(9, math.ceil(r["min_zoom"]) + 1))
        if r["pop_max"] >= 5_000_000:
            rank = min(rank, 5)
        elif r["adm0cap"] or r["pop_max"] >= 1_000_000:
            rank = min(rank, 6)
        name = r["name_en"] or r["name"]
        zh = {"Auckland": "奥克兰", "Washington": "华盛顿"}.get(name, r["name_zh"])
        yield label("city", rank, name, zh, *geom.points[0], code)

    for r, raw in records("geography_marine_polys"):
        if r["featurecla"] == "ocean":
            yield label("sea", 0, *OCEANS[r["name"].lower()])
        elif r["min_label"] <= 5 and r["name_zh"] and r["name_en"]:
            geom = shape(raw.__geo_interface__)
            # Some source records are narrow slivers along a shore. They make
            # poor anchors for labels and can overlap nearby airport codes.
            if geom.area < 0.12:
                continue
            # Use the pole of inaccessibility to keep the text over the water.
            x, y = shp.maximum_inscribed_circle(geom, tolerance=0.05).coords[0]
            yield label(
                "sea",
                max(3, math.ceil(r["min_label"])),
                r["name_en"],
                r["name_zh"],
                x,
                y,
            )


def groups():
    """Share a feature between objects that receive identical styling."""
    by_kind = defaultdict(list)
    for name, kind in [
        ("land", "land"),
        ("lakes", "lake"),
        ("rivers_lake_centerlines", "river"),
        ("admin_0_boundary_lines_land", "border"),
        ("admin_0_boundary_lines_maritime_indicator", "border"),
        ("admin_1_states_provinces_lines", "region"),
    ]:
        for r, raw in records(name):
            cls = r["featurecla"]
            if kind == "land" and cls == "Null island":
                continue
            if kind == "region" and cls not in {
                "Admin-1 boundary",
                "Admin-1 region boundary",
            }:
                continue
            if kind == "river" and not cls.startswith("River"):
                continue
            if kind == "border" and cls == "Overlay limit":
                continue
            rank = round(r["min_zoom"] if r["min_zoom"] is not None else 6)
            if kind == "region":
                rank = min(8, max(4, rank))
            marine = (
                name.endswith("_maritime_indicator")
                or r.get("type") == "Water Indicator"
            )
            disputed = kind == "border" and (
                "Disputed" in cls
                or cls.startswith(
                    ("Line of control", "Indefinite", "Indeterminant", "Unrecognized")
                )
            )
            geom = shape(raw.__geo_interface__)
            if not WGS84_MAP.covers(geom):
                geom = geom.intersection(WGS84_MAP)
            by_kind[(kind, rank, marine, disputed)].extend(shp.get_parts(geom))
    for key, parts in by_kind.items():
        if key[0] in ("land", "lake"):
            geom = shp.MultiPolygon(parts)
            if not geom.is_valid:
                geom = shp.union_all(parts)
        else:
            geom = shp.line_merge(shp.MultiLineString(parts))
        yield key, geom


def geography(grouped, low=False):
    # Tolerances and quantisation are in decimal degrees. Keep the full source
    # island inventory at the detailed level, even for islands smaller than a pixel.
    if low:
        tolerance = {"land": 0.15, "lake": 0.13, "border": 0.18, "river": 0.15}
        grid = 0.01
    else:
        tolerance = {
            "land": 0.008,
            "lake": 0.015,
            "border": 0.01,
            "river": 0.023,
            "region": 0.026,
        }
        grid = 0.001
    for (kind, rank, marine, disputed), geom in grouped:
        if low and (kind == "region" or rank > 2):
            continue
        polygon = kind in ("land", "lake")
        reduced = geom.simplify(tolerance[kind], preserve_topology=polygon)
        # Simplifying islands inside other rings can create nested shells.
        if polygon and not reduced.is_valid:
            reduced = shp.union_all(shp.get_parts(reduced))
        if kind == "land" and rank == 0:
            # The Antarctic polygon's closing edge follows 90° S. Keep its
            # longitude steps short enough for renderers that unwrap at 180°.
            reduced = shp.segmentize(reduced, max_segment_length=10)
        reduced = shp.set_precision(reduced, grid)
        if reduced.is_empty:
            continue
        if polygon:
            reduced = shp.orient_polygons(reduced)
            if reduced.geom_type == "Polygon":
                reduced = shp.MultiPolygon([reduced])
        elif reduced.geom_type == "LineString":
            reduced = shp.MultiLineString([reduced])
        props = {"maritime": marine, "disputed": disputed} if kind == "border" else {}
        yield feature(mapping(reduced), kind, rank, **props)


def validate(path, raw):
    data = json.loads(raw)
    kinds = Counter()
    country_codes = set()
    if data["type"] != "FeatureCollection":
        raise ValueError(f"{path.name}: expected GeoJSON")
    for feat in data["features"]:
        p = feat["properties"]
        kind = p["kind"]
        kinds[kind] += 1
        geom = shape(feat["geometry"])
        if geom.is_empty or not geom.is_valid or not WGS84_MAP.covers(geom):
            raise ValueError(
                f"{path.name}: {p}, {geom.bounds}, {shp.is_valid_reason(geom)}"
            )
        if not isinstance(p["rank"], int) or p["rank"] not in range(10):
            raise ValueError(f"{path.name}: bad rank {p}")
        if path.name == "labels.json":
            if geom.geom_type != "Point" or not p["name"] or not p["nameZh"]:
                raise ValueError(f"Incomplete label {p}")
            if kind != "sea" and len(p["iso2"]) != 2:
                raise ValueError(f"Missing geographic code {p}")
            if kind == "country":
                if p["iso2"] in country_codes:
                    raise ValueError(f"Duplicate country code {p}")
                country_codes.add(p["iso2"])
        else:
            polygon = kind in ("land", "lake")
            expected = "MultiPolygon" if polygon else "MultiLineString"
            if geom.geom_type != expected:
                raise ValueError(f"{path.name}: expected {expected} for {p}")
            parts = shp.get_parts(geom)
            for line in shp.get_rings(parts) if polygon else parts:
                xs = line.xy[0]
                if any(abs(x - y) > 180 for x, y in pairwise(xs)):
                    raise ValueError(f"{path.name}: uncut antimeridian crossing in {p}")
    if path.name == "labels.json":
        if kinds["country"] < 230 or kinds["city"] < 1_000 or kinds["sea"] < 7:
            raise ValueError(f"Missing label coverage: {kinds}")
    else:
        wanted = {"land", "lake", "border", "river"}
        if path.name == "world.geojson":
            wanted.add("region")
        if set(kinds) != wanted:
            raise ValueError(f"Missing geography: {kinds}")
    packed = len(gzip.compress(raw, compresslevel=9, mtime=0))
    print(f"{path.name}: {len(raw):,} B, {packed:,} B gzipped. {dict(kinds)}")


def output(name, features):
    data = {"type": "FeatureCollection", "features": list(features)}
    raw = (
        json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n"
    ).encode()
    path = OUT / name
    validate(path, raw)
    path.write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="Use only previously cached sources"
    )
    parser.add_argument(
        "--check", action="store_true", help="Check generated files without rebuilding"
    )
    parser.add_argument(
        "--only", choices=["textures", "vectors"], help="Limit to a single asset group"
    )
    args = parser.parse_args()
    vectors = args.only != "textures"
    textures = args.only != "vectors"
    if args.check:
        if vectors:
            for name in ["labels.json", "world-low.geojson", "world.geojson"]:
                validate(OUT / name, (OUT / name).read_bytes())
        if textures:
            for name in SIZES:
                check_texture(name, (OUT / name).read_bytes())
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sources = MANIFEST if vectors else ["land", "lakes", "admin_0_boundary_lines_land"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda name: download(name, args.offline), sources))
    if vectors:
        output("labels.json", labels())
        grouped = list(groups())
        output("world-low.geojson", geography(grouped, low=True))
        output("world.geojson", geography(grouped))
    if textures:
        write_textures(records, OUT)


if __name__ == "__main__":
    main()
