"""Synthetic regression tests for the through-service audit."""

from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import duckdb

import audit_connections as audit


class AuditTests(unittest.TestCase):
    def test_consecutive_same_aircraft_only(self):
        with tempfile.TemporaryDirectory() as tmp, duckdb.connect() as db:
            source = Path(tmp) / "test.parquet"
            db.execute("SET VARIABLE fixture = ?", [str(source)])
            db.execute(
                """
                COPY (
                    SELECT 'icaohex-001122' AS ICAO_Hex, reg, callsign,
                           '2026-08-05 0' || h || ':00:00' AS Track_Origin_DateTime_UTC,
                           '-' AS Track_Destination_DateTime_UTC
                    FROM (VALUES
                        (0, 'TEST1', 'AAA123'), (1, 'TEST1', 'AAA123'),
                        (2, 'TEST1', 'ZZZ456'), (3, 'TEST1', 'AAA123'),
                        (4, 'TEST2', 'AAA123'), (5, '-', 'AAA123'), (6, '-', 'AAA123')
                    ) AS t(h, reg, callsign)
                    ORDER BY h
                ) TO (getvariable('fixture')) (FORMAT PARQUET)
                """
            )
            with patch.object(audit, "WORK", Path(tmp)):
                target = audit.adjacency(db, source, True)
            pairs = db.execute("SELECT * FROM read_parquet(?)", [target]).fetchall()
            self.assertEqual(pairs, [(0, 1)])

    def itinerary(self, route, gaps=None):
        gaps = gaps or [50] * 8
        airports = {a: {"cityId": a, "country": "XX", "lat": 0, "lon": i * 2}
                    for i, a in enumerate(("AAA", "BBB", "CCC", "DDD"))}
        links, legs = {}, {}
        for week, gap in enumerate(gaps):
            t = datetime(2026, 8, 3, 7) + timedelta(weeks=week)
            for j, (a, b) in enumerate(zip(route, route[1:])):
                idx = week * 10 + j
                legs[idx] = audit.Leg(
                    idx, a, b, "AAA", "AAA123", "A320", t.date(), t,
                    t + timedelta(minutes=40), True, True, audit.distance(airports[a], airports[b])
                )
                if j:
                    links[idx - 1] = idx
                t += timedelta(minutes=40 + gap)
        return audit.collect(legs, links, airports, airports)[0], airports

    def test_multiple_stops_and_known_endpoint_contrast(self):
        events, airports = self.itinerary(["AAA", "BBB", "CCC", "DDD"])
        network = {
            "AAA": {"destinations": ["BBB", "CCC"], "throughOnly": 0},
            "BBB": {"destinations": ["CCC"], "throughOnly": 5},
            "CCC": {"destinations": ["DDD"], "throughOnly": 0},
            "DDD": {"destinations": [], "throughOnly": 0},
        }
        rows, known = audit.classify(events, airports, network, {("BBB", "CCC", "DDD")}, set())
        self.assertEqual(len(rows), 3)
        self.assertEqual(
            {row["status"] for row in rows}, {"via_verified", "nonstop_known", "unverified_market"}
        )
        missing, _, countries = audit.summaries(rows, network, airports, known)
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["exampleVia"], "BBB|CCC")
        self.assertEqual(missing[0]["status"], "review_only")
        self.assertEqual(countries[0]["bothSignals"], 0)

    def test_circular_chain_is_rejected_even_for_its_subpaths(self):
        events, _ = self.itinerary(["AAA", "BBB", "CCC", "AAA"])
        self.assertEqual(events, {})

    def test_delay_drift_and_stale_weekdays_are_rejected(self):
        for gaps in ([30, 120] * 4, [40, 42, 44, 46], [235] * 8):
            events, _ = self.itinerary(["AAA", "BBB", "CCC"], gaps)
            self.assertFalse(any(audit.stable(seq) for seq in events.values()))


if __name__ == "__main__":
    unittest.main()
