"""Regression checks for the FAA tables bundled with AirAtlas."""

import json
import unittest

import build


class Grades(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = build.build(build.SOURCE.read_text(encoding="utf8"))

    def test_snapshot(self):
        self.assertEqual(self.records, json.loads(build.OUTPUT.read_bytes()))
        self.assertEqual(len(self.records), 454)
        self.assertEqual(sum("certification" in r for r in self.records.values()), 441)
        self.assertEqual(sum("hub" in r for r in self.records.values()), 399)

    def test_design_is_separate(self):
        self.assertNotIn("reference", self.records["JFK"])
        for r in self.records.values():
            if "reference" in r:
                self.assertEqual(r["system"], "FAA ARC")
                self.assertRegex(r["reference"], r"^[A-E]-(I|II|III|IV|V|VI)$")
                self.assertLessEqual(r["referenceYear"], 2026)

    def test_lid_can_differ_from_iata(self):
        self.assertEqual(self.records["GUF"]["reference"], "C-III")
        self.assertNotIn("JKA", self.records)

    def test_unresolved_certifications_excluded(self):
        for code in ("OGS", "ILG"):
            self.assertNotIn("certification", self.records.get(code, {}))
            self.assertNotIn("arff", self.records.get(code, {}))
