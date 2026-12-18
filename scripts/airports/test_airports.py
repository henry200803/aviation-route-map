"""Offline tests for the checked-in directory and importer helpers."""

import csv
import json
import re
import tempfile
import unittest
from pathlib import Path

if __package__:
    from . import build
else:
    import build


class ImportTests(unittest.TestCase):
    def test_lengths_and_runway_ends(self):
        self.assertEqual(build.metres("13123"), 4000)
        self.assertEqual(build.metres("-33"), -10)
        self.assertIsNone(build.metres(""))
        self.assertEqual(build.runway_pair("6L", "24R"), "06L/24R")
        self.assertEqual(build.runway_pair("36", "18"), "36/18")
        for low, high in [
            ("04", "26"),
            ("04R", "22R"),
            ("0", "18"),
            ("H1", ""),
            ("", ""),
        ]:
            self.assertEqual(build.runway_pair(low, high), "")

    def test_closed_runways_helipads_and_bad_lengths_are_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "oa_runways.csv"
            path.write_text(
                "airport_ref,closed,le_ident,he_ident,length_ft,width_ft,surface\n"
                "1,0,09,27,3281,148,ASP\n"
                "1,1,08,26,3281,148,ASP\n"
                "1,0,H1,,500,500,CON\n"
                "1,0,03,21,2,,UNK\n"
                "1,0,,,1600,,GRS\n"
                "2,0,09,27,3281,148,ASP\n",
                encoding="utf-8",
            )
            rows = build.ourairports_runways(Path(tmp), {"ABC": {"id": "1"}})
            self.assertEqual(
                rows["ABC"],
                [
                    build.runway("09/27", 1000, 45, "ASP"),
                    build.runway("", 488, None, "GRS"),
                ],
            )

    def test_cache_integrity_and_duplicate_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "oa_airports.csv").write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError, "offline"):
                build.fetch(Path(tmp), offline=True)
        with self.assertRaisesRegex(ValueError, "PVG"):
            build.index_by_iata([{"iata": "PVG SHA"}, {"iata": "PVG"}])

    def test_geometry_checks_positions_length_orientation_and_dateline(self):
        site = {"lon": 179.999, "lat": 0}
        strip = {"length": 1113}
        a, b = (179.995, 0), (-179.995, 0)
        self.assertTrue(build.valid_endpoints(site, strip, a, b, "90"))
        self.assertFalse(build.valid_endpoints(site, strip, b, a, "90"))
        self.assertFalse(build.valid_endpoints(site, strip, a, (0, 0), ""))
        self.assertFalse(build.valid_endpoints(site, strip, a, a, ""))
        self.assertFalse(build.valid_endpoints(site, strip, a, (181, 0), ""))


class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads(build.DEFAULT_OUTPUT.read_text(encoding="utf-8"))
        cls.airports = {row["iata"]: row for row in cls.rows}

    def test_identifiers_and_localization(self):
        self.assertEqual(len(self.rows), len(self.airports))
        self.assertGreater(len(self.rows), 4000)
        icao = set()
        cities = {}
        for r in self.rows:
            code = r["iata"]
            self.assertRegex(code, r"^[A-Z]{3}$")
            self.assertRegex(r["country"], r"^[A-Z]{2}$")
            self.assertRegex(r["cityId"], rf"^{r['country']}-[A-Z]{{3}}$")
            self.assertRegex(r["tz"], r"^[A-Za-z_]+/[A-Za-z_0-9+/-]+$", code)
            if r["icao"]:
                self.assertRegex(r["icao"], r"^[A-Z]{4}$", code)
                self.assertNotIn(r["icao"], icao, code)
                icao.add(r["icao"])
            for field in ("city", "name"):
                self.assertTrue(r[field].strip(), code)
                self.assertRegex(r[field + "Zh"], r"[\u3400-\u9fff]", code)
            key = (r["city"], r["cityZh"], r.get("cityCode"))
            self.assertEqual(cities.setdefault(r["cityId"], key), key, code)
            self.assertIn(r["rank"], range(1, 6), code)
            self.assertLessEqual(abs(r["lat"]), 90, code)
            self.assertLessEqual(abs(r["lon"]), 180, code)

    def test_grouping_and_reassigned_codes(self):
        for city, expected in {
            "CN-SHA": {"PVG", "SHA"},
            "CN-BJS": {"PEK", "PKX"},
            "CN-CTU": {"CTU", "TFU"},
            "JP-TYO": {"HND", "NRT"},
            "US-NYC": {"JFK", "LGA", "EWR"},
        }.items():
            self.assertEqual(
                {r["iata"] for r in self.rows if r["cityId"] == city}, expected
            )
        self.assertEqual(self.airports["LAX"]["cityId"], "US-LAX")
        self.assertNotEqual(
            self.airports["YIC"]["cityId"], self.airports["LDS"]["cityId"]
        )
        self.assertNotEqual(
            self.airports["PDX"]["cityId"], self.airports["PWM"]["cityId"]
        )
        self.assertIn("MLH", self.airports["BSL"]["aliases"])
        self.assertNotIn("MLH", self.airports)
        self.assertNotIn("DAX", self.airports)
        self.assertEqual(self.airports["TEC"]["icao"], "SSVL")
        self.assertEqual(self.airports["TEC"]["tz"], "America/Sao_Paulo")
        self.assertEqual(self.airports["HET"]["nameZh"], "呼和浩特盛乐国际机场")

    def test_runway_units_and_major_hubs(self):
        for r in self.rows:
            if r["rank"] <= 3:
                for field in ("icao", "runways"):
                    self.assertTrue(r[field], r["iata"])
                self.assertIsNotNone(r["elevation"], r["iata"])
            ends = set()
            for strip in r["runways"]:
                self.assertTrue(100 <= strip["length"] <= 6000, (r["iata"], strip))
                if strip["width"] is not None:
                    self.assertGreater(strip["width"], 0)
                if strip["ends"]:
                    self.assertNotIn(strip["ends"], ends, r["iata"])
                    ends.add(strip["ends"])
                if re.fullmatch(r"\d{2}[LCR]?/\d{2}[LCR]?", strip["ends"]):
                    self.assertEqual(
                        build.runway_pair(*strip["ends"].split("/")), strip["ends"]
                    )
        for code, expected in {
            "PVG": [3400, 3800, 3800, 4000],
            "SHA": [3300, 3400],
            "LAX": [2721, 3318, 3382, 3939],
            "CDG": [2700, 2700, 4142, 4200],
        }.items():
            self.assertEqual(
                sorted(r["length"] for r in self.airports[code]["runways"]), expected
            )

    def test_no_orphaned_network_or_timetable_airports(self):
        index = build.ROOT / "data/network/network.json"
        network = json.loads(index.read_text(encoding="utf-8"))["airports"]
        required = set(network)
        for row in network.values():
            required.update(row["destinations"])
        for path in (build.ROOT / "data/verified").glob("*/schedules.json"):
            for route in json.loads(path.read_text(encoding="utf-8-sig"))["routes"]:
                required.update([route["from"], route["to"]])
                for flight in route["flights"]:
                    required.update(flight.get("via", []))
        self.assertFalse(
            required - self.airports.keys(), required - self.airports.keys()
        )
        with (build.HERE / "labels.csv").open(encoding="utf-8", newline="") as source:
            self.assertEqual(
                set(build.index_by_iata(csv.DictReader(source))), set(self.airports)
            )

    def test_runway_layouts_match_the_directory(self):
        path = build.DEFAULT_OUTPUT.with_name("runway-geometry.json")
        layouts = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreater(len(layouts), 2800)
        for code, pairs in layouts.items():
            airport = self.airports[code]
            expected = {s["ends"]: s for s in airport["runways"]}
            self.assertTrue(pairs, code)
            self.assertEqual(len(pairs), len({p["ends"] for p in pairs}), code)
            for pair in pairs:
                self.assertEqual(set(pair), {"a", "b", "ends"})
                self.assertTrue(pair["ends"])
                strip = expected[pair["ends"]]
                self.assertTrue(
                    build.valid_endpoints(airport, strip, pair["a"], pair["b"], ""),
                    pair,
                )
        for code in [
            "PVG",
            "SHA",
            "LAX",
            "JFK",
            "PEK",
            "PKX",
            "TFU",
            "CAN",
            "LHR",
            "HKG",
            "DXB",
        ]:
            self.assertEqual(
                len(layouts[code]), len(self.airports[code]["runways"]), code
            )
        self.assertEqual(layouts["PVG"][0]["ends"], "16L/34R")
        self.assertGreater(layouts["PVG"][0]["a"][1], layouts["PVG"][0]["b"][1])
        sha = layouts["SHA"]
        self.assertEqual([s["ends"] for s in sha], ["18L/36R", "18R/36L"])
        self.assertGreater(sha[0]["a"][0], sha[1]["a"][0])


if __name__ == "__main__":
    unittest.main()
