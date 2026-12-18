"""Equipment hints and georeferenced routes. Never infer a schedule from a track."""

import gzip
import json
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://aviation-edge.com/historical-flight-radar-and-flight-tracker-api/"

# F in a Boeing customer code (e.g. 737-8FE or 777-3F2) does not designate a
# freighter. Only recognize actual cargo variants and documented conversions.
FREIGHTER = re.compile(
    r"cargo|freight|\b(?:BCF|PCF|P2F|BDSF|DBSF|BPSF|MRTT)\b|ERF\b|"
    r"(?:777|747|767|737|757)-F[A-Z0-9]*\b|(?:777|747|767|737|757)-[A-Z0-9]{3}F\b|"
    r"(?:A3[0-9]{2}F)[0-9]?-|\(F\)|\b408F\b",
    re.IGNORECASE,
)


def km(a, b):
    x, y = radians(a[1]), radians(b[1])
    h = sin((x - y) / 2) ** 2 + cos(x) * cos(y) * sin(radians(a[0] - b[0]) / 2) ** 2
    return 12742 * asin(sqrt(min(1, max(h, 0))))


def points(rows):
    """Cut long gaps and implausible jumps, with no coordinate interpolation."""
    raw = []
    for row in rows:
        try:
            t = int(row["updated"])
            lon, lat = float(row["longitude"]), float(row["latitude"])
        except (KeyError, ValueError, TypeError):
            continue
        if abs(lon) <= 180 and abs(lat) <= 90 and abs(lon) + abs(lat) > 0.05 and 0 < t < 4102444800:
            raw.append((t, (round(lon, 5), round(lat, 5))))
    chunks = []
    group = []
    for t, p in sorted(raw, key=lambda v: v[0]):
        if group:
            last, q = group[-1]
            dt = t - last
            if dt <= 0:
                continue
            dist = km(p, q)
            if dt > 720 or dist > 230 or dist > dt * 0.39 + 4:
                if len(group) > 1:
                    chunks.append(group)
                group = []
            elif dist < 0.008:
                continue
        group.append((t, p))
    if len(group) > 1:
        chunks.append(group)
    return chunks


def extract_tracks(base: Path):
    sites = {
        a["iata"]: (a["lon"], a["lat"])
        for a in json.loads((ROOT / "public/data/airports.json").read_bytes())
    }
    tracks = {}
    types = {}

    def stamp(t):
        return datetime.fromtimestamp(t, UTC).isoformat().replace("+00:00", "Z")

    for f in sorted((base / "tracks").glob("*.json.gz")):
        prefix, flight, expected = f.name.split("-", 2)
        expected = expected.removesuffix(".json.gz")
        with gzip.open(f) as stream:
            items = json.load(stream)
        for item in items:
            origin = item.get("departure") or {}
            a = (origin.get("iataNumber") or "").upper()
            b = ((item.get("arrival") or {}).get("iataNumber") or "").upper()
            num = ((item.get("flight") or {}).get("iataNumber") or "").upper()
            local = (origin.get("scheduledTime") or "")[:10]
            kind = ((item.get("aircraft") or {}).get("icaoCode") or "").upper()
            if (
                prefix != a
                or num != flight
                or expected != local
                or a not in sites
                or b not in sites
                or a == b
            ):
                continue
            groups = points(item.get("flightPositions") or [])
            if not groups or sum(map(len, groups)) < 4:
                continue
            first, last = groups[0][0], groups[-1][-1]
            if last[0] - first[0] > 86400:
                continue
            # Reject a track heading away from both stated airport endpoints.
            if km(first[1], sites[a]) + km(last[1], sites[b]) > km(sites[a], sites[b]) * 0.86:
                continue
            if re.fullmatch("[A-Z0-9]{2,4}", kind):
                types[a + b, num, local] = kind
            tracks[a, b, num, local] = dict(
                number=num,
                date=local,
                type=kind,
                source=SOURCE,
                startUtc=stamp(first[0]),
                endUtc=stamp(last[0]),
                segments=[[p for t, p in g] for g in groups],
                **{"from": a, "to": b},
            )
    return types, tracks


def equipment_hints(base: Path, passenger_types: set[str]):
    """Match one model only; a forecast can never provide departure counts."""
    hints = defaultdict(Counter)
    freight = set()
    dates = set()
    for f in sorted((base.parent / "equipment").glob("*/*.json.gz")):
        with gzip.open(f) as stream:
            rows = json.load(stream)
        dates.add(f.parent.name)
        for r in rows:
            if r.get("codeshared") is not None:
                continue
            carrier = ((r.get("airline") or {}).get("iataCode") or "").upper()
            flight = ((r.get("flight") or {}).get("iataNumber") or "").upper()
            origin = ((r.get("departure") or {}).get("iataCode") or "").upper()
            dest = ((r.get("arrival") or {}).get("iataCode") or "").upper()
            kind = ((r.get("aircraft") or {}).get("modelCode") or "").upper()
            model = (r.get("aircraft") or {}).get("modelText") or ""
            if not carrier or not flight.startswith(carrier):
                continue
            if not re.fullmatch("[A-Z0-9]{2}[0-9]{1,4}[A-Z]?", flight):
                continue
            key = (origin + dest, carrier + re.sub("^0+", "", flight[2:]))
            if FREIGHTER.search(model):
                freight.add(key)
            elif kind in passenger_types:
                hints[key][kind] += 1
    return (
        {k: next(iter(c)) for k, c in hints.items() if len(c) == 1 and k not in freight},
        sorted(dates),
        freight.difference(hints),
    )
