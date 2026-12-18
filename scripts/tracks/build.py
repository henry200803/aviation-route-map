"""Rebuild the dated scheduled-passenger track samples from open ADSB.lol releases.

The pinned index lists byte offsets *within the joined tar*, not within each part.
Only the gzip members needed by the selected flights are requested. Python >=3.11.
"""

import argparse
import gzip
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
INDEX = Path(__file__).with_name('index.json')
OUTPUT = ROOT / 'data/tracks/tracks.json'
CACHE = ROOT / '.work/tracks/cache'
PART_SIZE = 2_000_000_000  # Split size in the pinned releases, bytes.
GAP = 120  # seconds
MAX_DISTANCE = 40  # km


def release_root(tag):
    if not re.fullmatch(r'v20\d\d\.\d\d\.\d\d-planes-readsb-(prod|staging)-\d+', tag):
        raise ValueError(f'Unknown release format: {tag}')
    return f'https://github.com/adsblol/globe_history_{tag[1:5]}/releases'


def download(record):
    tag, offset, size = record['release'], record['offset'], record['length']
    if not 0 < size <= 2_000_000 or offset < 0:
        raise ValueError('Unexpected trace size or offset')
    data = bytearray()
    while len(data) < size:
        index, start = divmod(offset + len(data), PART_SIZE)
        suffix = 'a' + chr(ord('a') + index)
        end = min(start + size - len(data), PART_SIZE) - 1
        url = f'{release_root(tag)}/download/{tag}/{tag}.tar.{suffix}'
        request = Request(url, headers={
            'Range': f'bytes={start}-{end}',
            'User-Agent': 'AirAtlas-Track-Builder/1.0',
        })
        with urlopen(request, timeout=45) as response:
            actual = response.headers.get('Content-Range', '')
            if response.status != 206 or not actual.startswith(f'bytes {start}-{end}/'):
                raise ValueError(f'{tag}: server did not honor range, refusing full archive')
            chunk = response.read(end - start + 2)
            if len(chunk) != end - start + 1:
                raise ValueError(f'{tag}: truncated archive range')
            data.extend(chunk)
    return data


def read_trace(key, record, cache, offline):
    if key != record['sha256'][:12] or not re.fullmatch('[a-f0-9]{12}', key):
        raise ValueError('Invalid index entry')
    path = cache / f'{key}.json.gz'
    if not path.exists() and offline:
        raise FileNotFoundError(f'{path} is missing, run once without --offline')
    raw = path.read_bytes() if path.exists() else download(record)
    if hashlib.sha256(raw).hexdigest() != record['sha256']:
        raise ValueError(f'{key}: failed trace digest check')
    trace = json.loads(gzip.decompress(raw))
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return trace


def distance(a, b):
    """Great-circle separation in km, safe at the antimeridian."""
    lon1, lat1 = map(math.radians, a)
    lon2, lat2 = map(math.radians, b)
    x = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 12_742 * math.asin(math.sqrt(min(1, x)))


def utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def extract(flight, index, traces):
    """Filter one service and split unsampled parts. No points are synthesized."""
    start, end = [datetime.fromisoformat(flight[k]).timestamp() for k in ('after', 'before')]
    samples, urls, types, airframes = [], [], set(), set()
    for key in flight['files']:
        trace = traces[key]
        airframes.add(trace['icao'])
        if trace.get('t'):
            types.add(trace['t'])
        tag = index['files'][key]['release']
        urls.append(f'{release_root(tag)}/tag/{tag}')
        for row in trace['trace']:
            timestamp = trace['timestamp'] + row[0]
            if not start <= timestamp < end:
                continue
            if row[9] != 'adsb_icao' or row[3] in (None, 'ground'):
                continue
            lon, lat = row[2], row[1]
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                continue
            callsign = ((row[8] or {}).get('flight') or '').strip()
            if callsign and callsign != flight['callsign']:
                raise ValueError(f'{flight["number"]}: conflicting callsign {callsign}')
            samples.append((timestamp, (lon, lat), bool(callsign), row[6]))
    if len(airframes) != 1 or len(types) > 1:
        raise ValueError(f'{flight["number"]}: different aircraft in the same leg')

    runs = []
    for sample in sorted(samples):
        timestamp, xy, _, flags = sample
        if runs:
            previous = runs[-1][-1]
            elapsed = timestamp - previous[0]
            step = distance(previous[1], xy)
            if elapsed <= 0 or xy == previous[1]:
                continue
            if (not (flags & 2) and elapsed <= GAP and
                    step <= min(MAX_DISTANCE, elapsed * 0.43 + 0.15)):
                runs[-1].append(sample)
                continue
        runs.append([sample])

    # A callsign is only present in some readsb updates. Require positive
    # identification for every run, including runs after a reception gap.
    runs = [run for run in runs if len(run) > 1 and any(p[2] for p in run)]
    if not runs:
        raise ValueError(f'{flight["number"]}: no identified track')
    result = {k: flight[k] for k in ('number', 'date', 'from', 'to')}
    if types:
        result['type'] = next(iter(types))
    result.update(startUtc=utc(runs[0][0][0]), endUtc=utc(runs[-1][-1][0]), source=urls[0])
    if len(urls) > 1:
        result['sources'] = urls
    result['segments'] = [[p[1] for p in run] for run in runs]
    return result


def build(index, cache, offline):
    traces = {key: read_trace(key, record, cache, offline)
              for key, record in index['files'].items()}
    return [extract(row, index, traces) for row in index['flights']]


def validate(tracks):
    known = set()
    for row in tracks:
        key = tuple(row[k] for k in ('number', 'date', 'from', 'to'))
        if key in known or row['from'] == row['to'] or not row['segments']:
            raise ValueError(f'Invalid or duplicate track: {key}')
        known.add(key)
        if row['startUtc'] >= row['endUtc']:
            raise ValueError(f'Invalid observation time range: {key}')
        for run in row['segments']:
            if len(run) < 2 or not all(-180 <= x <= 180 and -90 <= y <= 90 for x, y in run):
                raise ValueError(f'Invalid coordinates: {key}')
            if any(distance(a, b) > MAX_DISTANCE for a, b in zip(run, run[1:])):
                raise ValueError(f'Unexpected gap within a segment: {key}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check the published artifact without downloading')
    parser.add_argument('--offline', action='store_true', help='Rebuild only from locally cached archive members')
    parser.add_argument('--cache', type=Path, default=CACHE)
    args = parser.parse_args()
    index = json.loads(INDEX.read_text(encoding='utf-8'))
    if args.check:
        tracks = json.loads(OUTPUT.read_text(encoding='utf-8'))
        metadata = ('number', 'date', 'from', 'to')
        if [[t[k] for k in metadata] for t in tracks] != [[t[k] for k in metadata] for t in index['flights']]:
            raise ValueError('Published legs differ from source index')
    else:
        tracks = build(index, args.cache, args.offline)
    validate(tracks)
    if not args.check:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(tracks, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
    pieces = [segment for track in tracks for segment in track['segments']]
    print(f'{len(tracks)} dated legs, {len(pieces)} segments, {sum(map(len, pieces)):,} observations')


if __name__ == '__main__':
    main()
