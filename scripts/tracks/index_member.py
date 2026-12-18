"""Find the archive byte ranges for a known scheduled passenger service.

Use the operating callsign of a verified commercial service. The output is
suitable for the files section of index.json. No aircraft identifiers are emitted.
"""

import argparse
import gzip
import hashlib
import json
import re
import tarfile
from pathlib import Path

if __package__:
    from .build import release_root
else:
    from build import release_root


def locate(archive, release, callsign):
    """Read a local, joined, uncompressed tar. Members inside are gzipped."""
    release_root(release)
    if not re.fullmatch(r'[A-Z]{3}\d[A-Z0-9]{0,4}', callsign):
        raise ValueError('Specify the observed ICAO callsign for the scheduled service')
    matches = {}
    with tarfile.open(archive, mode='r:') as tar:
        for member in tar:
            if not (member.isfile() and 0 < member.size <= 2_000_000):
                continue
            if not re.fullmatch(r'(\./)?traces/[a-f0-9]{2}/trace_full_[a-f0-9]{6}\.json', member.name):
                continue
            with tar.extractfile(member) as f:
                raw = f.read()
            payload = gzip.decompress(raw)
            if callsign.encode('ascii') not in payload:
                continue
            info = json.loads(payload)
            if not any(((row[8] or {}).get('flight') or '').strip() == callsign for row in info['trace']):
                continue
            sha = hashlib.sha256(raw).hexdigest()
            matches[sha[:12]] = {
                'release': release,
                'offset': member.offset_data,
                'length': member.size,
                'sha256': sha,
            }
    return matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--release', required=True, help='GitHub release tag')
    parser.add_argument('--callsign', required=True, help='Published operating callsign, e.g. CES745')
    args = parser.parse_args()
    result = locate(args.archive, args.release, args.callsign)
    if not result:
        raise SystemExit('No match for this callsign in the archive')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
