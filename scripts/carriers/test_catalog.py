"""Offline regression checks for the airline directory."""

import csv
import hashlib
import io
import json
import unittest
from email.message import Message
from unittest.mock import MagicMock, patch

import build


class CatalogTests(unittest.TestCase):
    def test_identifiers_and_precedence(self):
        rows, index = build.read_catalog()
        self.assertNotIn("", index)
        self.assertEqual(index["CA"]["icao"], "CCA")
        self.assertEqual(index["CCD"]["nameZh"], "大连航空")
        self.assertEqual(index["E4"]["icao"], "ENT")
        self.assertEqual(index["ABJ"]["name"], "Abaeté Aviação")
        self.assertEqual(index["FM"]["icao"], "CSH")
        self.assertEqual(index["IJ"]["name"], "SPRING JAPAN")
        self.assertTrue(index["DA"]["nameZh"])
        self.assertEqual(json.loads(build.serialize(rows)), json.loads(build.OUTPUT.read_bytes()))

    def test_duplicate_icao_fails(self):
        rows, _ = build.read_catalog()
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows([rows[0], dict(rows[0], iata="")])
        buf.seek(0)
        with patch("pathlib.Path.open", return_value=buf):
            with self.assertRaisesRegex(ValueError, "duplicate code"):
                build.read_catalog()

    def test_unsafe_urls(self):
        for value in ("http://air.example/a", "https://user@air.example", "data:image/png,abc"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build.check_url(value)

    def test_image_response_and_digest(self):
        payload = b"opaque image bytes"
        item = ("https://air.example/icon.png", {
            "icao": "XYZ", "sha256": hashlib.sha256(payload).hexdigest(),
        })
        response = MagicMock()
        response.headers = Message()
        response.headers["Content-Type"] = "image/png"
        with patch.object(build, "build_opener") as opener:
            opener.return_value.open.return_value.__enter__.return_value = response
            response.read.return_value = payload
            self.assertEqual(build.probe(item), "")
            response.read.return_value = b"different"
            self.assertIn("changed content", build.probe(item))
            response.headers.replace_header("Content-Type", "text/html")
            self.assertIn("non-image", build.probe(item))


if __name__ == "__main__":
    unittest.main()
