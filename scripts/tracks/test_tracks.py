"""Offline checks for archive selection, track integrity and discontinuities."""

import gzip
import io
import json
import tarfile
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import build, index_member
else:
    import build
    import index_member


TAG = 'v2026.12.14-planes-readsb-staging-0'
BASE = datetime.fromisoformat('2026-12-14T00:00Z').timestamp()


def point(secs, lon, *, alt=29_000, flight='CES745', flags=0, source='adsb_icao'):
    return [secs, -37, lon, alt, None, None, flags, None, {'flight': flight}, source]


def extract(rows):
    index = {'files': {'a': {'release': TAG}}}
    traces = {'a': {'timestamp': BASE, 'icao': '000000', 'trace': rows}}
    flight = {
        'number': 'MU745', 'callsign': 'CES745', 'from': 'AKL', 'to': 'EZE',
        'date': '2026-12-14', 'after': '2026-12-14T00:00Z', 'before': '2026-12-14T01:00Z',
        'files': ['a'],
    }
    return build.extract(flight, index, traces)


class TrackChecks(unittest.TestCase):
    def test_missing_data_is_not_filled(self):
        track = extract([
            point(1, 179.90, alt='ground'), point(3, 179.99), point(13, -179.99),
            point(190, -179.1), point(195, -179.09), point(196, -179.08, source='mlat'),
            point(205, -179.06, flags=2), point(215, -179.04),
            point(500, -177.99, flight=''), point(505, -177.98, flight=''),
        ])
        self.assertEqual(track['segments'], [
            [(179.99, -37), (-179.99, -37)],
            [(-179.1, -37), (-179.09, -37)],
            [(-179.06, -37), (-179.04, -37)],
        ])
        self.assertEqual(track['startUtc'], '2026-12-14T00:00:03Z')
        self.assertEqual(track['endUtc'], '2026-12-14T00:03:35Z')
        self.assertNotIn('icao', track)
        self.assertNotIn('type', track)

    def test_speed_jump_and_duplicate_point(self):
        track = extract([point(1, 1), point(2, 1), point(10, 1.01), point(20, 80), point(30, 80.01)])
        self.assertEqual(len(track['segments']), 2)
        self.assertEqual(len(track['segments'][0]), 2)

    def test_conflicting_service_rejected(self):
        with self.assertRaisesRegex(ValueError, 'conflicting callsign'):
            extract([point(1, 1), point(4, 1.01, flight='CES746')])

    def test_archive_member_recovers_exact_payload(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / 'joined.tar'
            payload = gzip.compress(json.dumps({'trace': [point(8, 1)]}).encode())
            with tarfile.open(path, mode='w:') as tar:
                info = tarfile.TarInfo('./traces/00/trace_full_000000.json')
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
            self.assertFalse(index_member.locate(path, TAG, 'CES746'))
            members = index_member.locate(path, TAG, 'CES745')
            key, record = next(iter(members.items()))
            self.assertEqual(path.read_bytes()[record['offset']:record['offset']+record['length']], payload)
            with patch.object(build, 'download', return_value=payload):
                trace = build.read_trace(key, record, Path(parent), False)
                self.assertEqual(trace['trace'], [point(8, 1)])
            (Path(parent) / f'{key}.json.gz').write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError, 'digest'):
                build.read_trace(key, record, Path(parent), True)

    def test_published_legs_have_a_scheduled_counterpart(self):
        routes = set()
        for file in (build.ROOT / 'data/verified').glob('*/schedules.json'):
            schedule = json.loads(file.read_text(encoding='utf-8-sig'))
            monday = date.fromisoformat(schedule['week'])
            for route in schedule['routes']:
                for service in route['flights']:
                    if not service.get('via'):
                        for day in service['days']:
                            travel_day = monday + timedelta(days=int(day) - 1)
                            routes.add((route['from'], route['to'], service['number'], travel_day.isoformat()))
        tracks = json.loads(build.OUTPUT.read_text(encoding='utf-8'))
        build.validate(tracks)
        for record in tracks:
            key = (record['from'], record['to'], record['number'], record['date'])
            self.assertIn(key, routes)
            self.assertNotIn('icao', record)
            self.assertNotIn('reg', record)


if __name__ == '__main__':
    unittest.main()
