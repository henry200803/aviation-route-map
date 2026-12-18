"""Run with python -m unittest discover -s scripts/tpe."""

import csv
import json
import unittest
from collections import Counter

from build import OUTPUT, SOURCE, active_days, build, in_scope, parse_clock, protected_pairs


class TpeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with SOURCE.open(encoding="utf8", newline="") as handle:
            cls.rows = list(csv.DictReader(handle))
        cls.protected = protected_pairs()
        cls.table, cls.stats = build(cls.rows, cls.protected)
        cls.routes = {(r["from"], r["to"]): r for r in cls.table["routes"]}

    def test_rebuild_and_priority(self):
        self.assertEqual(self.table, json.loads(OUTPUT.read_text(encoding="utf8")))
        self.assertTrue(self.routes)
        self.assertFalse(self.protected.intersection(self.routes))
        self.assertNotIn(("TPE", "PVG"), self.routes)
        self.assertNotIn(("LAX", "TPE"), self.routes)
        self.assertNotIn(("TPE", "UKB"), self.routes)
        self.assertFalse(in_scope("JX7301", "TPE", "AUH"))
        self.assertFalse(in_scope("CI2763", "TPE", "CGK"))
        self.assertTrue(in_scope("CI2130", "TPE", "CTS"))

    def test_clock_and_calendar(self):
        self.assertEqual(parse_clock("05:25+2"), ("05:25", 2))
        self.assertEqual(parse_clock("19:10-1"), ("19:10", -1))
        with self.assertRaises(ValueError):
            parse_clock("23:65")
        self.assertEqual(active_days({"start": "2026-12-16", "end": "2026-12-19",
                                      "days": "13567"}), "356")
        with self.assertRaises(ValueError):
            active_days({"start": "2026-12-16", "end": "2026-12-19", "days": "113"})

    def test_exact_dedupe_and_conflict(self):
        sample = next(r for r in self.rows if r["number"] == "CI100")
        table, _ = build([sample, sample], set())
        self.assertEqual(len(table["routes"][0]["flights"]), 1)
        with self.assertRaises(ValueError):
            build([sample, {**sample, "departs": "22:00"}], set())

    def test_marketing_and_airframe(self):
        # The public data feed has AE5001. Its operating number is MU5002.
        # Test on an isolated extraction should the wider atlas add that pair.
        table, _ = build(self.rows, set())
        flights = [f for r in table["routes"] for f in r["flights"]]
        self.assertFalse(any(f["number"] == "AE5001" for f in flights))
        self.assertTrue(any(f["number"] == "MU5002" and f["airline"] == "MU" for f in flights))
        ae = [f for f in flights if f["number"] == "AE991"]
        self.assertEqual({f["type"]: f["days"] for f in ae}, {"A333": "146", "A21N": "2357"})
        self.assertTrue(all(f["airline"] == "CI" and f["departs"] == "08:30" for f in ae))
        self.assertTrue(any(f["number"] == "CI104" and f["type"] == "" for f in flights))

    def test_physical_movements_and_itineraries(self):
        table, _ = build(self.rows, set())
        legs = [(r, f) for r in table["routes"] for f in r["flights"] if f["number"] in ("CI53", "CI54")]
        counts = Counter()
        movements = set()
        for r, f in legs:
            if r["from"] == "BNE" and f["number"] == "CI54":
                self.assertEqual(f["departs"], "23:10")
            if "via" in f:
                self.assertEqual(f["via"], ["BNE"])
                self.assertEqual(f["arrivalDay"], 1)
            counts[r["from"], r["to"]] += len(f["days"])
            for day in f["days"]:
                movements.add((r["from"], f["number"], f["departs"], day))
        self.assertEqual(counts["TPE", "BNE"], 6)
        self.assertEqual(counts["BNE", "TPE"], 6)
        self.assertEqual(counts["TPE", "AKL"], 5)
        self.assertEqual(counts["AKL", "TPE"], 5)
        self.assertEqual(sum(counts.values()), 32)
        self.assertEqual(len(movements), 22)

    def test_all_partial_and_unique(self):
        for pair, route in self.routes.items():
            self.assertFalse(route["complete"])
            self.assertTrue(route["sources"])
            self.assertTrue(all(ref in self.table["sources"] for ref in route["sources"]))
            ids = [(f["airline"], f["number"], d) for f in route["flights"] for d in f["days"]]
            self.assertEqual(len(ids), len(set(ids)), pair)


if __name__ == "__main__":
    unittest.main()
