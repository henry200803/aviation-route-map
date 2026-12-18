"""Rasterize georeferenced RGB masks for the equirectangular WebGL texture."""

import math
from collections import defaultdict
from io import BytesIO

import aggdraw
import shapely as shp
from PIL import Image
from shapely.geometry import shape

SIZES = {"features-small.png": (2048, 1), "features.png": (8192, 3)}


def raw_vectors(records):
    """Keep the polar cap and all source vertices, independently of the GeoJSON."""
    layers = defaultdict(list)
    for layer in ["land", "lakes", "admin_0_boundary_lines_land"]:
        for r, raw in records(layer):
            cls = r["featurecla"]
            if cls == "Null island":
                continue
            if layer == "admin_0_boundary_lines_land":
                if r["type"] != "Land" or cls == "Overlay limit":
                    continue
                layer_name = (
                    "border"
                    if cls.startswith("International boundary")
                    else "uncertain"
                )
            else:
                layer_name = layer
            layers[layer_name].extend(shp.get_parts(shape(raw.__geo_interface__)))
    return layers


def path_for(lines, scale, closed=False):
    path = aggdraw.Path()
    for line in lines:
        coords = iter(line.coords)
        x, y = next(coords)
        path.moveto((180 + x) * scale, (90 - y) * scale)
        for x, y in coords:
            path.lineto((180 + x) * scale, (90 - y) * scale)
        if closed:
            path.close()
    return path


def rasterize(vectors, width, stroke):
    size = (width, width // 2)
    scale = width / 360
    land, border, coast = (aggdraw.Draw("L", size, 0) for _ in range(3))
    for key, color in [("land", 255), ("lakes", 0)]:
        for polygon in vectors[key]:
            rings = shp.get_rings(polygon)
            fill = path_for(rings, scale, closed=True)
            land.path(fill, brush=aggdraw.Brush(color))
            # The meridian and southern edge close polygons. They are not shores.
            west, south, east, _ = polygon.bounds
            if west < -179.99999 or east > 179.99999 or south < -89.99999:
                cut = shp.clip_by_rect(
                    polygon.boundary, -179.99999, -89.99999, 179.99999, 89.99999
                )
                outline = path_for(shp.get_parts(cut), scale)
            else:
                outline = fill
            # Avoid outlining sub-pixel islets with full-width solid discs.
            coverage = min(1, math.sqrt(polygon.area) * scale / stroke)
            coast.path(
                outline, pen=aggdraw.Pen(255, stroke, opacity=round(255 * coverage))
            )
    for key, color in [("uncertain", 128), ("border", 255)]:
        merged = shp.line_merge(shp.MultiLineString(vectors[key]))
        border.path(
            path_for(shp.get_parts(merged), scale), pen=aggdraw.Pen(color, stroke)
        )
    channels = [
        Image.frombytes("L", size, layer.tobytes()) for layer in (land, border, coast)
    ]
    return Image.merge("RGB", channels)


def check_texture(name, raw):
    width, stroke = SIZES[name]
    with Image.open(BytesIO(raw)) as image:
        if image.mode != "RGB" or image.size != (width, width // 2):
            raise ValueError(f"{name}: expected 2:1 RGB mask of width {width}")
        image.load()

        def sample(lon, lat):
            return image.getpixel(
                (int((180 + lon) * width / 360), int((90 - lat) * width / 360))
            )

        for lon, lat, land in [
            (105, 35, 255),
            (-98, 38, 255),
            (135, -24, 255),
            (0, -89, 255),
            (-140, 0, 0),
            (25, 88, 0),
            (-87, 47.6, 0),
        ]:
            if sample(lon, lat)[0] != land:
                raise ValueError(f"{name}: unexpected land value near {lon}, {lat}")
        if sample(-110, 49)[1] < 100 or sample(130, 21)[1] != 0:
            raise ValueError(f"{name}: unexpected border channel")
        # Along the straight 49th parallel the sum of subpixel coverages is
        # the line's thickness in texels, independent of its pixel alignment.
        x, y = int(70 * width / 360), int(41 * width / 360)
        thickness = (
            sum(image.getpixel((x, row))[1] for row in range(y - 4, y + 5)) / 255
        )
        if abs(thickness - stroke) > 0.05:
            raise ValueError(
                f"{name}: expected {stroke}px stroke, found {thickness:.2f}px"
            )
        if sample(121.84, 31.1)[2] < 100 or sample(-118.5, 34.015)[2] < 100:
            raise ValueError(f"{name}: missing shoreline near Shanghai or Los Angeles")
        if sample(-179.999, 67)[2] or sample(0, -89.999)[2]:
            raise ValueError(f"{name}: spurious shoreline on the wrap seam or pole")
        if image.getextrema() != ((0, 255),) * 3:
            raise ValueError(f"{name}: missing channel range")
    print(f"{name}: {len(raw):,} B, {width} × {width // 2}, {stroke}px")


def write_textures(records, out):
    vectors = raw_vectors(records)
    for name, (width, stroke) in SIZES.items():
        with rasterize(vectors, width, stroke) as image, BytesIO() as buffer:
            image.save(buffer, format="PNG", compress_level=9)
            raw = buffer.getvalue()
        check_texture(name, raw)
        (out / name).write_bytes(raw)
