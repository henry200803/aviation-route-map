"""Synthetic through-service rules. No provider files or credentials."""

import unittest

if __package__:
    from .through import connect
else:
    from through import connect


def sector(out, arrive, day, movement="landed"):
    return {
        "departs": out,
        "arrives": arrive,
        "arrivalDay": day,
        "type": "A359",
        "basis": "timetable",
        "movement": movement,
    }


class ThroughTests(unittest.TestCase):
    def setUp(self):
        self.path = ("AAA", "BBB", "CCC")
        self.records = {
            ("AAA", "BBB", "XY", "XY71", 7): sector("21:30", "02:10", 1),
            ("BBB", "CCC", "XY", "XY71", 8): sector("03:55", "07:00", 0, "departed"),
        }

    def match(self):
        return connect(self.records, self.path, "XY", "XY71", 7)

    def test_valid_cross_week(self):
        trip = self.match()
        self.assertEqual(trip["via"], ["BBB"])
        self.assertEqual(trip["departs"], "21:30")
        self.assertEqual(trip["arrivalDay"], 1)
        self.assertEqual(trip["movement"], "departed")
        self.assertEqual(trip["sectors"][1], ["03:55", "07:00", 0])

    def test_different_carrier(self):
        self.assertIsNone(connect(self.records, self.path, "YZ", "XY71", 7))

    def test_different_flight(self):
        self.assertIsNone(connect(self.records, self.path, "XY", "XY72", 7))

    def test_wrong_local_day(self):
        self.records["BBB", "CCC", "XY", "XY71", 7] = self.records.pop(("BBB", "CCC", "XY", "XY71", 8))
        self.assertIsNone(self.match())

    def test_long_layover_not_matched(self):
        self.records["BBB", "CCC", "XY", "XY71", 8]["departs"] = "08:30"
        self.assertIsNone(self.match())

    def test_late_evening_rollover(self):
        self.records["AAA", "BBB", "XY", "XY71", 7] = sector("17:00", "23:15", 0)
        self.assertEqual(self.match()["arrivalDay"], 1)

    def test_no_follow_on(self):
        self.records.clear()
        self.assertIsNone(self.match())

    def test_two_stops_and_weakest_evidence(self):
        self.path = ("AAA", "BBB", "CCC", "DDD")
        self.records["CCC", "DDD", "XY", "XY71", 8] = sector("08:20", "18:00", 0, "plan")
        self.assertEqual(self.match()["movement"], "plan")
        self.assertEqual(self.match()["via"], ["BBB", "CCC"])
