"""Offline checks for direction, scope and monthly passenger flight counts."""

import gzip
import json
import unittest

from scripts.eurostat import build


def report(*rows):
    body = "\n".join([",".join(build.HEADERS), *rows]) + "\n"
    return build.summarize(body.encode())["routes"]


class EurostatTests(unittest.TestCase):
    def test_source_snapshot(self):
        raw = gzip.decompress(build.SNAPSHOT.read_bytes())
        edition = build.summarize(raw)
        self.assertEqual(edition, json.loads(build.OUTPUT.read_bytes()))
        catalog = json.loads((build.ROOT / "public/data/airports.json").read_bytes())
        countries = {a["country"] for a in catalog}
        pairs = {(r["from"], r["to"]): r for r in edition["routes"]}
        self.assertEqual(len(pairs), len(edition["routes"]))
        self.assertEqual(len(pairs), 935)
        self.assertEqual(pairs["AT", "DE"]["operators"][0]["departures"], 2177)
        self.assertEqual(pairs["DE", "AT"]["operators"][0]["departures"], 2172)
        self.assertEqual(pairs["GR", "CY"]["month"], "2026-09")
        for (a, b), row in pairs.items():
            self.assertIn(a, countries)
            self.assertIn(b, countries)
            self.assertNotEqual(a, b)
            self.assertIn(row["reporting"], ["departure", "arrival"])
            self.assertGreater(row["operators"][0]["departures"], 0)

    def test_same_month_uses_departure_and_excludes_nonscheduled(self):
        rows = report(
            "2026-07,CAF_PAS_ARR,FR,DE,62,2,1,65",
            "2026-07,CAF_PAS_DEP,DE,FR,61,2,1,64",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["from"], rows[0]["to"]), ("DE", "FR"))
        self.assertEqual(rows[0]["reporting"], "departure")
        self.assertEqual(rows[0]["operators"][0]["departures"], 61)

    def test_latest_month_reverses_arrival(self):
        rows = report(
            "2026-07,CAF_PAS_DEP,DE,FR,61,2,1,64",
            "2026-08,CAF_PAS_ARR,FR,DE,12,7,1,20",
        )
        self.assertEqual((rows[0]["from"], rows[0]["to"]), ("DE", "FR"))
        self.assertEqual(rows[0]["reporting"], "arrival")
        self.assertEqual(rows[0]["month"], "2026-08")
        self.assertEqual(rows[0]["operators"][0]["departures"], 12)

    def test_later_zero_is_not_an_older_positive(self):
        rows = report(
            "2026-06,CAF_PAS_DEP,DE,FR,22,0,0,22",
            "2026-07,CAF_PAS_DEP,DE,FR,0,17,0,17",
            "2026-07,CAF_PAS_DEP,DE,AT,3,0,0,3",
        )
        self.assertEqual([r["to"] for r in rows], ["AT"])

    def test_invalid_reports_do_not_pass(self):
        for source in [
            "2026-08,CAF_PAS_DEP,FR,FR,41,0,0,41",
            "2026-08,CAF_PAS_DEP,FR,US,41,0,0,41",
            "2026-08,CAF_PAS_DEP,FR,EU27_2020,41,0,0,41",
            "2026-08,CAF_PAS_DEP,FR,ES,40,0,0,41",
            "2026-08,CAF_PAS,FR,ES,41,0,0,41",
            "2026-08,PAS_BRD_DEP,FR,ES,41,0,0,41",
            "2026-08,CAF_PAS_DEP,FR,ES,3.2,0,0,3.2",
            "2026-11,CAF_PAS_DEP,FR,ES,41,0,0,41",
        ]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                report(source)
        source = "2026-08,CAF_PAS_DEP,FR,ES,41,0,0,41"
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            report(source, source)


if __name__ == "__main__":
    unittest.main()
