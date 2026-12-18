"""Offline regression checks for the December 2026 CAA snapshot."""

import json
import unittest
from collections import Counter

from build import OUTPUT, build, collect, operating_days


class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload, cls.stats = build()
        cls.routes = {(r["from"], r["to"]): r for r in cls.payload["routes"]}

    def flights(self, number):
        return [f for r in self.routes.values() for f in r["flights"] if f["number"] == number]

    def days(self, number):
        return "".join(sorted("".join(f["days"] for f in self.flights(number))))

    def test_reviewed_snapshot(self):
        self.assertEqual(self.payload, json.loads(OUTPUT.read_text(encoding="utf8")))
        self.assertEqual(self.payload["week"], "2026-12-14")
        self.assertEqual(len(self.routes), 111)
        self.assertEqual(sum(len(f["days"]) for r in self.routes.values() for f in r["flights"]), 2264)
        self.assertEqual(self.stats["overlaps"], 65)
        self.assertEqual(self.stats["withdrawn"], 4)
        self.assertEqual(self.stats["excluded"], 94)

    def test_calendar_intersection(self):
        row = {"ScheduleStartDate": "2026/12/17", "ScheduleEndDate": "2026/12/19", "WeekDay": "1034067"}
        self.assertEqual(operating_days(row), "46")
        with self.assertRaises(ValueError):
            operating_days({**row, "WeekDay": "1234537"})
        self.assertEqual(self.days("B78601"), "67")
        self.assertEqual(self.days("B78977"), "57")
        self.assertEqual(self.days("B78978"), "57")

    def test_network_and_sources(self):
        seen = set()
        for route in self.routes.values():
            self.assertTrue(route["sources"])
            for key in route["sources"]:
                self.assertTrue(self.payload["sources"][key]["url"].startswith("https://"))
            for flight in route["flights"]:
                self.assertRegex(flight["days"], r"^[1-7]+$")
                self.assertRegex(flight["departs"], r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
                self.assertRegex(flight["arrives"], r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
                self.assertRegex(flight["type"], r"^[A-Z0-9]{3,4}$")
                self.assertEqual(flight["arrivalDay"], 0)
                for day in flight["days"]:
                    key = (route["from"], route["to"], flight["number"], day)
                    self.assertNotIn(key, seen)
                    seen.add(key)

    def test_explicit_exclusions(self):
        self.assertFalse(self.flights("VJ5981"))
        self.assertFalse(self.flights("JX306"))
        self.assertFalse(self.flights("B79109"))
        self.assertFalse(self.flights("BR2400"))
        self.assertEqual(self.days("AE1261"), "1456")
        self.assertEqual(self.days("B78829"), "167")
        self.assertFalse(self.routes["TSA", "KNH"]["complete"])
        self.assertEqual(self.flights("B7502")[0]["airline"], "BR")
        self.assertEqual(self.flights("AE217")[0]["airline"], "CI")
        self.assertEqual(self.flights("AE217")[0]["number"], "AE217")

    def test_operating_code_duplicate_and_extra_stop(self):
        row = {
            "DepartureAirport": "TSA", "ArrivalAirport": "PVG", "Airline": "B7",
            "FlightNumber": "B7502", "CodeShareInfo": "BR2400", "Flag": "A",
            "WeekDay": "0204007", "DepartureDateTime": "0800", "ArrivalDateTime": "1000",
            "AircraftType": "321", "ScheduleStartDate": "2026/12/14",
            "ScheduleEndDate": "2026/12/20", **{f"TransitAirport_{i}": "" for i in range(1, 6)},
        }
        share = {**row, "Airline": "BR", "FlightNumber": "BR2400", "CodeShareInfo": ""}
        stop = {**row, "FlightNumber": "B7555", "TransitAirport_1": "XMN"}
        events = list(collect("9973", [share, stop, row], Counter()))
        self.assertEqual([item[2] for item in events], ["2", "4", "7"])
        self.assertTrue(all(item[3]["number"] == "B7502" for item in events))

    def test_taipei_to_shanghai(self):
        expected = {("TSA", "SHA"): 26, ("TSA", "PVG"): 13, ("TPE", "PVG"): 68}
        for pair, count in expected.items():
            self.assertTrue(self.routes[pair]["complete"])
            self.assertEqual(sum(len(f["days"]) for f in self.routes[pair]["flights"]), count)
        self.assertEqual({f["type"] for f in self.flights("CI501")}, {"A359", "B77W"})
        self.assertEqual({f["days"]: f["arrives"] for f in self.flights("FM802")},
                         {"1357": "13:55", "246": "14:15"})
        self.assertEqual(len(self.flights("AE303")), 1)
        self.assertEqual(self.flights("AE303")[0]["departs"], "10:20")


if __name__ == "__main__":
    unittest.main()
