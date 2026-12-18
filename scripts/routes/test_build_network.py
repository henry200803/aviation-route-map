"""Run with python -m unittest discover -s scripts/routes."""

import hashlib
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .build_network import DATA, archive_csv, build, unpack
else:
    from build_network import DATA, archive_csv, build, unpack


def fixture():
    return {
        "airports.csv": (
            b"iata,icao,weekly_departures,seasonal_destinations,through_only_destinations,as_of\n"
            b"AAA,AAAA,0,1,2,2026-01-01\n"
            b"BBB,BBBB,8,0,0,2026-01-01\n"
            b"CCC,CCCC,0,0,0,2026-01-01\n"
        ),
        "routes.csv": b"from_iata,to_iata,as_of\nAAA,BBB,2026-01-01\n",
    }


class TestNetwork(unittest.TestCase):
    def test_direction_and_zero(self):
        data = build(fixture())
        a = data["airports"]
        self.assertEqual(data["date"], "2026-01-01")
        self.assertEqual(a["AAA"], {
            "weekly": 0, "seasonal": 1, "throughOnly": 2, "destinations": ["BBB"]
        })
        self.assertEqual(a["BBB"]["destinations"], [])
        self.assertEqual(a["CCC"]["destinations"], [])

    def test_bad_inputs(self):
        for label, row in (
            ("self-loop", b"AAA,AAA,2026-01-01\n"),
            ("duplicate route", b"AAA,BBB,2026-01-01\n"),
            ("unknown airport", b"XXX,BBB,2026-01-01\n"),
            ("mixed dates", b"BBB,AAA,2026-01-02\n"),
            ("missing field", b"BBB,,2026-01-01\n"),
        ):
            with self.subTest(label=label), self.assertRaises(ValueError):
                inputs = fixture()
                inputs["routes.csv"] += row
                build(inputs)
        for label, row in (
            ("duplicate code", b"BBB,BBBB,1,1,0,2026-01-01\n"),
            ("invalid count", b"DDD,DDDD,-1,0,0,2026-01-01\n"),
            ("stale code alias", b"MLH,EEEE,1,0,0,2026-01-01\n"),
        ):
            with self.subTest(label=label), self.assertRaises(ValueError):
                inputs = fixture()
                inputs["airports.csv"] += row
                build(inputs)

    def test_exclusions_do_not_carry_into_a_new_snapshot(self):
        inputs = {name: blob.replace(b"AAA", b"EHU").replace(b"BBB", b"SZX")
                  for name, blob in fixture().items()}
        a = build(inputs)["airports"]
        self.assertEqual(a["EHU"]["destinations"], ["SZX"])
        self.assertEqual(a["EHU"]["weekly"], 0)

    def test_archive_preserves_original_csvs(self):
        with tempfile.TemporaryDirectory() as tmp:
            inputs = fixture()
            path = archive_csv(inputs, "2026-01-01", Path(tmp))
            self.assertEqual(unpack(path), inputs)
            inputs["routes.csv"] += b"BBB,AAA,2026-01-01\n"
            with self.assertRaises(ValueError):
                archive_csv(inputs, "2026-01-01", Path(tmp))

    def test_published_snapshot(self):
        inputs = unpack(DATA / "whatflieswhere-2026-12-18.zip")
        for name, digest in {
            "airports.csv": "9b27b7a6092800eae73a4d46100096297ca6a420cc75279106d84d7e8c2450c0",
            "routes.csv": "624679403825b5386e706f6ef52213a42e1c79a02284da49025314169ce8a484",
        }.items():
            self.assertEqual(hashlib.sha256(inputs[name]).hexdigest(), digest)
        a = build(inputs)["airports"]
        pairs = {(i, j) for i, item in a.items() for j in item["destinations"]}
        self.assertEqual(len(a), 3127)
        self.assertEqual(len(pairs), 51175)
        self.assertEqual(len({frozenset(pair) for pair in pairs}), 26279)
        self.assertEqual(len({airport for pair in pairs for airport in pair}), 3118)
        self.assertEqual(a["PVG"]["weekly"], 5060)
        self.assertEqual(a["SHA"]["weekly"], 2732)
        self.assertEqual(a["PVG"]["throughOnly"], 9)
        self.assertEqual(a["SHA"]["throughOnly"], 8)
        self.assertEqual(sum(row["throughOnly"] for row in a.values()), 1121)
        self.assertIn(("PVG", "LAX"), pairs)
        self.assertNotIn("MLH", a)
        self.assertEqual(a["BSL"]["weekly"], 525)
        self.assertEqual(len(a["BSL"]["destinations"]), 117)
        self.assertEqual(a["BSL"]["destinations"].count("PRN"), 1)
        self.assertIsNone(a["EHU"]["weekly"])
        self.assertFalse(any("EHU" in pair or "MLH" in pair for pair in pairs))
        domestic = {"CTS", "HND", "IBR", "KIJ", "KOJ", "MMJ", "NGS", "OKA", "SDJ", "SHI"}
        self.assertEqual(set(a["UKB"]["destinations"]), domestic)
        self.assertEqual({i for i, j in pairs if j == "UKB"}, domestic)
        self.assertIsNone(a["UKB"]["weekly"])


if __name__ == "__main__":
    unittest.main()
