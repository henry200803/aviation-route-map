"""Offline checks for the two reviewed through-service collections."""

import json
import unittest
from pathlib import Path


DATA = Path(__file__).resolve().parents[2] / "data" / "verified"


def schedule(name):
    return json.loads((DATA / name / "schedules.json").read_text(encoding="utf-8"))


class TestThroughServices(unittest.TestCase):
    def test_reviewed_collections(self):
        for name, markets, total in (("hkg-through", 10, 60), ("br-through", 18, 96)):
            with self.subTest(name=name):
                data = schedule(name)
                self.assertEqual(data["week"], "2026-12-14")
                routes = data["routes"]
                self.assertEqual(len({(r["from"], r["to"]) for r in routes}), markets)
                departures = set()
                for route in routes:
                    self.assertTrue(set(route["sources"]) <= data["sources"].keys())
                    for flight in route["flights"]:
                        self.assertEqual(len(flight["via"]), 1)
                        self.assertNotIn(flight["via"][0], (route["from"], route["to"]))
                        for day in flight["days"]:
                            key = route["from"], flight["number"], day
                            self.assertNotIn(key, departures)
                            departures.add(key)
                self.assertEqual(len(departures), total)

    def test_origin_day_and_type_changes(self):
        flights = {
            (f["number"], day): f
            for name in ("hkg-through", "br-through")
            for route in schedule(name)["routes"]
            for f in route["flights"]
            for day in f["days"]
        }
        self.assertEqual(flights["CX530", "1"]["type"], "A359")
        self.assertEqual(flights["CX530", "2"]["type"], "A333")
        self.assertEqual(flights["EK385", "7"]["arrivalDay"], 1)
        self.assertEqual(flights["EK248", "7"]["arrivalDay"], 2)
        # AC90 flies YYZ-GRU on Monday but the matching EZE leg is absent.
        self.assertNotIn(("AC90", "1"), flights)
        self.assertEqual(flights["AC90", "2"]["via"], ["GRU"])
        self.assertEqual(flights["LX92", "2"]["type"], "B77W")
        self.assertEqual(flights["ET506", "1"]["departs"], "09:40")
        self.assertIn(("TK15", "5"), flights)


if __name__ == "__main__":
    unittest.main()
