"""Synthetic equipment, passenger exclusions and portable station filenames."""

import gzip
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .normalize import REVIEWED_CARGO_RISK
    from .references import FREIGHTER, equipment_hints
    from .settings import station_file
else:
    from normalize import REVIEWED_CARGO_RISK
    from references import FREIGHTER, equipment_hints
    from settings import station_file


class EvidenceTests(unittest.TestCase):
    def test_customer_code_is_not_a_freighter_indicator(self):
        for label in ("Boeing 737-8FE", "Boeing 777-3F2(ER)", "Boeing 737-9F2(ER)", "A321-251NX"):
            self.assertIsNone(FREIGHTER.search(label))

    def test_dedicated_and_converted_freighters(self):
        for label in (
            "Boeing 777-FB5",
            "Boeing 767-34AF(ER)",
            "A321-231(P2F)",
            "737-8AS(BCF)",
            "Boeing 737-790(BDSF)",
            "ATR 72-500(F)",
            "777-F",
            "Airbus A300F4-605R",
        ):
            with self.subTest(aircraft=label):
                self.assertIsNotNone(FREIGHTER.search(label))

    def test_scoped_mixed_fleet_numbers(self):
        for number in ("KE315", "KE503", "KE249", "AS7097", "AF6732", "AC7252", "IJ410"):
            self.assertIsNotNone(REVIEWED_CARGO_RISK.fullmatch(number))
        for number in ("KE3150", "KE858", "AS101", "AF72", "IJ35", "MU745", "LA8085"):
            self.assertIsNone(REVIEWED_CARGO_RISK.fullmatch(number))

    def test_model_ambiguity(self):
        def row(number, typ, model):
            return {
                "airline": {"iataCode": "XY"},
                "departure": {"iataCode": "AAA"},
                "arrival": {"iataCode": "BBB"},
                "flight": {"iataNumber": number},
                "aircraft": {"modelCode": typ, "modelText": model},
            }

        records = [
            row("XY011", "B738", "Boeing 737-8FE"),
            row("XY12", "B738", "Boeing 737-8FE"),
            row("XY12", "A320", "A320"),
            row("XY13", "B738", "737-8AS(BCF)"),
            row("XY14", "B738", "737-8AS(BCF)"),
            row("XY14", "B738", "737-8FE"),
        ]
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "equipment" / "2027-01-11"
            folder.mkdir(parents=True)
            (folder / "AAA.json.gz").write_bytes(gzip.compress(json.dumps(records).encode()))
            models, dates, suspected = equipment_hints(Path(temp) / "2026-12-07", {"B738", "A320"})
        self.assertEqual(models, {("AAABBB", "XY11"): "B738"})
        self.assertEqual(dates, ["2027-01-11"])
        self.assertEqual(suspected, {("AAABBB", "XY13")})

    def test_windows_reserved_codes_are_reversible(self):
        for code in ("AUX", "CON", "NUL", "PRN"):
            self.assertEqual(station_file(code), f"IATA-{code}.json.gz")
        self.assertEqual(station_file("PVG"), "PVG.json.gz")
        with self.assertRaises(ValueError):
            station_file("../")
