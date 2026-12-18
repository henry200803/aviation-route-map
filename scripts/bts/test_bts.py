"""Regression tests on synthetic rows plus the pinned monthly release."""

import csv
import gzip
import io
import json
import unittest

import build

BASE = {
    "YEAR": "2026",
    "MONTH": "9",
    "DATA_SOURCE": "IU",
    "CLASS": "F",
    "AIRCRAFT_CONFIG": "1",
    "AIRCRAFT_TYPE": "889",
    "ORIGIN_COUNTRY": "US",
    "ORIGIN": "LAX",
    "DEST_COUNTRY": "TW",
    "DEST": "TPE",
    "AIRLINE_ID": "19930",
    "CARRIER": "UA",
    "UNIQUE_CARRIER_NAME": "United Airlines",
    "DEPARTURES_SCHEDULED": "30.00",
    "DEPARTURES_PERFORMED": "29.00",
    "SEATS": "8100.00",
    "PASSENGERS": "7500.00",
}


def test_data(*extra):
    source = [BASE, *extra]
    return build.summarize(source, "2026-09", {"LAX": {"TPE"}, "TPE": {"LAX"}}, {"UA"})[
        0
    ]


class BTS(unittest.TestCase):
    def test_form_only_selects_expected_inputs(self):
        fields = build.form_fields(
            '<input name="query" type="hidden" value="skip"><form id="form1">'
            '<input type="hidden" name="__VIEWSTATE" value="x&amp;y" />'
            '<input type="checkbox" name="chkshowNull" />'
            '<input type="checkbox" name="ORIGIN"/>'
            '<input type="submit" name="btnDownload" value="Download"/></form>'
        )
        self.assertEqual(
            fields, {"__VIEWSTATE": "x&y", "ORIGIN": "on", "btnDownload": "Download"}
        )

    def test_passenger_filter(self):
        rejected = [
            dict(BASE, CLASS="G"),
            dict(BASE, CLASS="L"),
            dict(BASE, CLASS="P"),
            dict(BASE, AIRCRAFT_CONFIG="2"),
            dict(BASE, DEPARTURES_PERFORMED="0"),
            dict(BASE, PASSENGERS="0"),
            dict(BASE, SEATS="0"),
            dict(BASE, DEST="DFW"),
            dict(BASE, DEST="LAX"),
            dict(BASE, DATA_SOURCE="DF"),
        ]
        data = test_data(*rejected)
        self.assertEqual(
            data["routes"][0]["operators"],
            [
                {
                    "airline": "UA",
                    "type": "B789",
                    "body": "wide",
                    "departures": 29,
                    "scheduled": 30,
                },
            ],
        )

    def test_sparse_one_way_is_excluded_without_schedule(self):
        weak = dict(
            BASE,
            DATA_SOURCE="IF",
            CARRIER="XX",
            AIRLINE_ID="003",
            DEPARTURES_SCHEDULED="0",
            DEPARTURES_PERFORMED="1",
        )
        self.assertEqual(len(test_data(weak)["routes"][0]["operators"]), 1)
        frequent = dict(weak, DEPARTURES_PERFORMED="4")
        self.assertEqual(len(test_data(frequent)["routes"][0]["operators"]), 2)
        reverse = dict(
            weak, ORIGIN="TPE", DEST="LAX", ORIGIN_COUNTRY="TW", DEST_COUNTRY="US"
        )
        self.assertEqual(len(test_data(weak, reverse)["routes"]), 2)

    def test_grouped_codes_keep_aircraft_family(self):
        foreign = dict(
            BASE,
            CARRIER="BR",
            AIRLINE_ID="1105",
            DATA_SOURCE="IF",
            UNIQUE_CARRIER_NAME="Eva Airways",
            AIRCRAFT_TYPE="637",
            ORIGIN="TPE",
            DEST="LAX",
            ORIGIN_COUNTRY="TW",
            DEST_COUNTRY="US",
            DEPARTURES_SCHEDULED="0",
            DEPARTURES_PERFORMED="9",
        )
        data = test_data(foreign, dict(foreign, AIRCRAFT_TYPE="627"))
        self.assertEqual(
            data["routes"][1]["operators"],
            [
                {
                    "airline": "BR",
                    "type": "",
                    "body": "wide",
                    "family": "Boeing 777",
                    "departures": 18,
                },
            ],
        )
        self.assertEqual(build.equipment("000"), ("", "unknown", ""))
        self.assertEqual(data["carrierLabels"], {"BR": "Eva Airways"})

    def test_invalid_counts_month_or_filer(self):
        for row in [
            dict(BASE, MONTH="10"),
            dict(BASE, DEPARTURES_PERFORMED="1.5"),
            dict(BASE, ORIGIN_COUNTRY="CN"),
            dict(BASE, CARRIER="07Q"),
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                test_data(row)

    def test_published_examples(self):
        source = gzip.decompress((build.OUTPUT / "t100-2026-09.csv.gz").read_bytes())
        self.assertEqual(len(list(csv.DictReader(io.StringIO(source.decode())))), 45512)
        data, counts = build.build(source, "2026-09")
        air = json.loads((build.ROOT / "public/data/airports.json").read_bytes())
        markets = {x["iata"]: x["country"] for x in air}
        routes = {
            (r["from"], r["to"]): sum(op["departures"] for op in r["operators"])
            for r in data["routes"]
        }
        self.assertEqual(len(routes), counts["pairs"])
        self.assertEqual(sum(routes.values()), counts["departures"])
        self.assertEqual(routes["PVG", "LAX"], 72)
        self.assertEqual(routes["TPE", "LAX"], 148)
        self.assertEqual(routes["TPE", "GUM"], 9)
        self.assertNotIn(("PVG", "OKC"), routes)
        for origin, dest, expected in [("TW", "US", 714), ("US", "TW", 715)]:
            self.assertEqual(
                sum(
                    n
                    for (a, b), n in routes.items()
                    if markets[a] == origin and markets[b] == dest
                ),
                expected,
            )
        self.assertFalse(
            any(
                "days" in op or "number" in op or "departs" in op
                for r in data["routes"]
                for op in r["operators"]
            )
        )


if __name__ == "__main__":
    unittest.main()
