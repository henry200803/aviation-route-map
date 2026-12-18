"""Regression tests for the Australian approvals audit and services ledger."""

import csv
import unittest
from collections import Counter

import audit
import build


class AustraliaTest(unittest.TestCase):
    def setUp(self):
        with (build.HERE / "services.csv").open(encoding="utf-8") as source:
            self.ledger = {r["number"]: r for r in csv.DictReader(source)}

    def test_does_not_promote_code_share_or_freight(self):
        sample = [
            (1, "AIRLINE X AAA-BBB-CCC vv"),
            (2, "7 A330-300 EEE-FFF vv"),
            (3, "A) 0-5 B737Max8 903 KUL-DPS-SYD vv"),
            (4, "7 B737Max8 903 KUL-DPS-SYD vv"),
            (5, "SCHEDULED FREIGHT SERVICES"),
            (6, "2 B747F HKG-MEL-SYD"),
        ]
        self.assertEqual(audit.extract(sample), {"KUL-DPS-SYD": [3, 4]})

    def test_unverified_and_out_of_week(self):
        candidates = {"AAA-BBB-CCC": [1], "IST-KUL-SYD": [32]}
        statuses = [x["status"] for x in audit.audit(candidates, {})]
        self.assertEqual(statuses, ["review", "out_of_week"])

    def test_commercial_rights(self):
        out = build.expand(self.ledger["QR988"])
        self.assertEqual([(a, b) for a, b, *_ in out], [("DOH", "CBR"), ("DOH", "MEL")])
        with self.assertRaisesRegex(ValueError, "domestic sale"):
            build.expand(dict(self.ledger["QR989"], commercial_legs="12"))

    def test_date_line(self):
        self.assertEqual(build.clock("14:30-1"), ("14:30", -1))
        self.assertEqual(build.clock("00:25+2"), ("00:25", 2))
        self.assertEqual(build.shift("247", 1), "135")
        bad = dict(self.ledger["JQ115"], inbound="20:05")
        with self.assertRaisesRegex(ValueError, "nonstop"):
            build.expand(bad)

    def test_temporal_consistency(self):
        with self.assertRaisesRegex(ValueError, "Bad time"):
            build.expand(dict(self.ledger["EK412"], stop_arrive="07:00"))
        with self.assertRaisesRegex(ValueError, "stop time"):
            build.expand(dict(self.ledger["AY145"], stop_leave="16:41"))

    def test_pinned_edition(self):
        data = build.build()
        days = Counter()
        through = Counter()
        for route in data["routes"]:
            for flight in route["flights"]:
                days[flight["number"]] += len(flight["days"])
                if flight.get("via"):
                    through[flight["number"]] += len(flight["days"])
        self.assertEqual(
            (len(data["routes"]), len(days), sum(days.values())), (66, 32, 462)
        )
        self.assertEqual(sum(through.values()), 154)
        self.assertEqual(days["QR989"], 14)
        self.assertEqual(days["EK413"], 21)
        self.assertNotIn("JQ115", through)
        self.assertEqual(through["QF201"], 1)


if __name__ == "__main__":
    unittest.main()
