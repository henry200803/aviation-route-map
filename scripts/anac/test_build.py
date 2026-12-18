"""Offline regression checks for the reviewed December 2026 SIROS extract."""

import json
import math
import unittest
from collections import Counter
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

if __package__:
    from .build import OUTPUT, WEEK, build, catalog, iter_legs
else:
    from build import OUTPUT, WEEK, build, catalog, iter_legs


class BrazilScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build()
        cls.airports = catalog()
        cls.routes = {(r["from"], r["to"]): r for r in cls.data["routes"]}

    def test_pinned_week_and_counts(self):
        self.assertEqual(self.data, json.loads(OUTPUT.read_text(encoding="utf-8")))
        self.assertEqual(self.data["week"], "2026-12-14")
        self.assertEqual(len(self.routes), 1194)
        self.assertEqual(len(self.routes), len(self.data["routes"]))
        counts = Counter()
        for (origin, dest), route in self.routes.items():
            countries = {self.airports[code]["country"] for code in (origin, dest)}
            self.assertIn("BR", countries)
            self.assertEqual(route["complete"], countries == {"BR"})
            counts[route["complete"]] += sum(len(f["days"]) for f in route["flights"])
        self.assertEqual(counts, {True: 16317, False: 3233})

    def test_unique_local_dates_and_evidence(self):
        keys = set()
        for pair, route in self.routes.items():
            for flight in route["flights"]:
                refs = flight.get("sources", route["sources"])
                self.assertTrue(refs)
                self.assertTrue(set(refs) <= self.data["sources"].keys())
                self.assertEqual("".join(sorted(set(flight["days"]))), flight["days"])
                if not flight["type"]:
                    self.assertEqual(flight["body"], "wide")
                for day in flight["days"]:
                    key = (*pair, flight["number"], day)
                    self.assertNotIn(key, keys)
                    keys.add(key)

    def test_calendar_boundaries_and_local_numbers(self):
        # These two Brazilian departures share one UTC day, filed under
        # GLO Z1744 and GLO 1744. They fall on different local dates.
        flights = self.routes["BSB", "CWB"]["flights"]
        times = {(d, f["departs"]) for f in flights if f["number"] == "G31744" for d in f["days"]}
        self.assertTrue({("1", "21:30"), ("2", "20:55")} <= times)
        sunday = [f for f in self.routes["GRU", "JFK"]["flights"]
                  if f["number"] == "AA950" and "7" in f["days"]]
        self.assertEqual(len(sunday), 1)
        self.assertEqual((sunday[0]["departs"], sunday[0]["arrivalDay"]), ("23:00", 1))
        self.assertEqual(self.routes["CWB", "TEC"]["flights"][0]["airline"], "2F")
        self.assertEqual(self.routes["CWB", "TEC"]["flights"][0]["number"], "AD5445")

    def test_only_scheduled_passenger_legs(self):
        # No ET cargo flight, unverified domestic cabotage, or whole through
        # itinerary can leak into this collection of individual legs.
        self.assertEqual(len(list(iter_legs(self.airports))), 25263)
        self.assertNotIn(("PEK", "GRU"), self.routes)
        self.assertNotIn(("PEK", "MAD"), self.routes)
        self.assertFalse(any(f["airline"] == "TP" for f in self.routes["CWB", "GIG"]["flights"]))
        self.assertFalse(any(f["number"] == "ET3500" for r in self.routes.values() for f in r["flights"]))
        china = [f for f in self.routes["MAD", "GRU"]["flights"] if f["number"] == "CA897"]
        self.assertEqual({(f["days"], f["arrives"]) for f in china}, {("147", "05:30"), ("3", "05:25")})

    def test_plausible_gate_to_gate_speeds(self):
        # A local time interpreted as UTC made ADD-GRU exceed 1,500 km/h
        # before review. This is a sanity check, not a flight-time estimator.
        for (origin, dest), route in self.routes.items():
            a, b = self.airports[origin], self.airports[dest]
            x, y = math.radians(a["lat"]), math.radians(b["lat"])
            delta = math.radians(a["lon"] - b["lon"])
            km = 6371 * math.acos(math.sin(x) * math.sin(y) + math.cos(x) * math.cos(y) * math.cos(delta))
            for f in route["flights"]:
                for d in f["days"]:
                    depart = WEEK + timedelta(days=int(d) - 1)
                    arrive = depart + timedelta(days=f["arrivalDay"])
                    start = datetime.combine(depart, time.fromisoformat(f["departs"]), ZoneInfo(a["tz"]))
                    end = datetime.combine(arrive, time.fromisoformat(f["arrives"]), ZoneInfo(b["tz"]))
                    hours = (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds() / 3600
                    self.assertGreater(hours, 0, f)
                    self.assertLess(km / hours, 1000, f)


if __name__ == "__main__":
    unittest.main()
