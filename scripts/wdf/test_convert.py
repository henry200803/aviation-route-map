"""Synthetic timetable tests. No OAG files, credentials or network required."""

import csv
import io
import json
import unittest
from collections import Counter
from contextlib import redirect_stderr
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __package__:
    from .convert import ServicePolicy, convert, main, write_snapshot
else:
    from convert import ServicePolicy, convert, main, write_snapshot

MONDAY = date(2026, 12, 14)
# Intentionally different column order from the standard headerless layout.
ROW = {
    "Service Type": "J",
    "Carrier Code": "XY",
    "Service Number": "0007",
    "Operational Suffix": "",
    "Departure Port Code": "AAA",
    "Arrival Port Code": "BBB",
    "Departure Time": "0025",
    "Arrival Time": "0842",
    "Arrival Day": "",
    "Days Of Operation": "1234567",
    "Effective From Date": "20260801",
    "Effective To Date": "20270401",
    "Stops": "0",
    "Specific Equipment Type": "32Q",
    "Specific Equipment Type ICAO": "A21N",
    "Equipment Change": "",
    "Comment 010/050": "",
    "Operating/Non-Operating Marker": "",
    "Ghost Flight": "",
    "Duplicate Services": "",
    "Shared Airline Designator Code": "",
    "Shared Airline Designator Name": "",
    "Restriction": "",
    "Full Routing": "AAABBB",
    "Intermediate Ports": "",
    "Government Approval": "",
    "Ignored Field": 'A, "quoted" value',
}
THROUGH = {
    "Arrival Port Code": "CCC",
    "Arrival Time": "1330",
    "Stops": "1",
    "Intermediate Ports": "BBB",
    "Full Routing": "AAABBBCCC",
}


def csv_source(*changes, fields=tuple(ROW), delimiter=","):
    source = io.StringIO(newline="")
    writer = csv.DictWriter(source, fields, delimiter=delimiter, extrasaction="ignore")
    writer.writeheader()
    for row in changes:
        writer.writerow(ROW | row)
    source.seek(0)
    return source


def flights(*changes, **kwargs):
    return convert(csv_source(*changes), MONDAY, **kwargs)["routes"][0]["flights"]


class WdfTests(unittest.TestCase):
    def test_output_schema_and_source(self):
        data = convert(csv_source({}), MONDAY, snapshot=date(2026, 12, 12))
        self.assertEqual(data["week"], "2026-12-14")
        self.assertIn("2026-12-12", data["sources"]["wdf"]["title"])
        self.assertEqual(
            data["routes"],
            [
                {
                    "from": "AAA",
                    "to": "BBB",
                    "complete": False,
                    "sources": ["wdf"],
                    "flights": [
                        {
                            "airline": "XY",
                            "number": "XY7",
                            "days": "1234567",
                            "type": "A21N",
                            "departs": "00:25",
                            "arrives": "08:42",
                            "arrivalDay": 0,
                        }
                    ],
                }
            ],
        )

    def test_scheduled_passengers_only(self):
        rows = [
            {"Service Type": c, "Service Number": str(i)}
            for i, c in enumerate("JSFVMHAWEDNIXKTPCBGURQLO", 1)
        ]
        self.assertEqual([f["number"] for f in flights(*rows)], ["XY1", "XY2"])

    def test_other_service_policy_is_isolated_from_default(self):
        regular = {}
        shuttle = {"Service Type": "S", "Service Number": "8"}
        shuttle_only = ServicePolicy(frozenset({"S"}), lambda restriction: not restriction)
        items = flights(regular, shuttle, policy=shuttle_only)
        self.assertEqual([f["number"] for f in items], ["XY8"])
        self.assertEqual(len(flights(regular, shuttle)), 2)

    def test_nonstop_local_traffic_only(self):
        reject = [
            {"Stops": "01"},
            {"Ghost Flight": "G"},
            {"Government Approval": "Y"},
            {"Arrival Port Code": "AAA"},
            {"Restriction": "IP"},
            {"Restriction": "H"},
            {"Restriction": "KP"},
        ]
        self.assertEqual(convert(csv_source(*reject), MONDAY)["routes"], [])
        for restriction in ["", "B", "C", "F", "FP", "ICM"]:
            with self.subTest(restriction=restriction):
                self.assertEqual(len(flights({"Restriction": restriction})), 1)

    def test_through_opt_in_does_not_double_count_departures(self):
        first_leg = {"Full Routing": "AAABBBCCC"}
        last_leg = {
            "Full Routing": "AAABBBCCC",
            "Departure Port Code": "BBB",
            "Arrival Port Code": "CCC",
            "Departure Time": "0925",
            "Arrival Time": "1330",
        }
        data = convert(csv_source(first_leg, last_leg, THROUGH), MONDAY)
        self.assertEqual(len(data["routes"]), 2)
        # Matching legs and Full Routing alone cannot create an extra service.
        data = convert(csv_source(first_leg, last_leg), MONDAY, include_through=True)
        self.assertEqual(len(data["routes"]), 2)
        counts = Counter()
        data = convert(
            csv_source(first_leg, last_leg, THROUGH), MONDAY, include_through=True, counts=counts
        )
        self.assertEqual(len(data["routes"]), 3)
        self.assertNotIn("via", data["routes"][0]["flights"][0])
        self.assertEqual(data["routes"][1]["flights"][0]["via"], ["BBB"])
        self.assertEqual(counts["route_instances"], 21)
        self.assertEqual(counts["through_instances"], 7)
        self.assertEqual(counts["departures"], 14)

    def test_multi_stop_subsection_and_partial_operating_dei(self):
        row = THROUGH | {
            "Stops": "2",
            "Intermediate Ports": "DDDBBB",
            "Full Routing": "XXXAAADDDBBBCCCYYY",
            "Comment 010/050": "011",
        }
        self.assertEqual(flights(row, include_through=True)[0]["via"], ["DDD", "BBB"])
        for changes in [
            {"Comment 010/050": "015"},
            {"Comment 010/050": "055"},
            {"Equipment Change": "Y"},
        ]:
            data = convert(csv_source(row | changes), MONDAY, include_through=True)
            self.assertEqual(data["routes"], [])

    def test_reject_unverifiable_paths(self):
        for changes in [
            {"Intermediate Ports": ""},
            {"Full Routing": ""},
            {"Stops": "2"},
            {"Stops": "0"},
            {"Full Routing": "AAACCCBBB"},
            {"Intermediate Ports": "AAA", "Full Routing": "AAAAAACCC"},
        ]:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "line 2:"):
                flights(THROUGH | changes, include_through=True)

    def test_through_requires_extra_columns(self):
        for column in ["Equipment Change", "Full Routing"]:
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, column):
                source = csv_source(THROUGH, fields=[c for c in ROW if c != column])
                convert(source, MONDAY, include_through=True)

    def test_nonstop_and_through_on_different_days(self):
        nonstop = {
            "Arrival Port Code": "CCC",
            "Full Routing": "AAACCC",
            "Days Of Operation": "1357",
        }
        through = THROUGH | {"Days Of Operation": "246"}
        pairs = flights(nonstop, through, include_through=True)
        self.assertEqual([f["days"] for f in pairs], ["1357", "246"])
        self.assertNotIn("via", pairs[0])
        self.assertEqual(pairs[1]["via"], ["BBB"])

    def test_marketing_ghost_and_unmarked_duplicates(self):
        data = [
            {
                "Operating/Non-Operating Marker": "O",
                "Comment 010/050": "010",
                "Duplicate Services": "AX 0033/Y3 402",
            },
            {"Carrier Code": "AX", "Service Number": "33"},
            {"Carrier Code": "Y3", "Service Number": "402", "Comment 010/050": "050"},
            {"Carrier Code": "Y4", "Operating/Non-Operating Marker": "N"},
            {"Carrier Code": "Y5", "Ghost Flight": "1"},
        ]
        counts = Counter()
        self.assertEqual(flights(*reversed(data), counts=counts), flights({}))
        self.assertEqual(counts["departures"], 7)
        self.assertEqual(counts["marketing"], 2)
        self.assertEqual(counts["duplicate_aliases"], 7)

    def test_shared_operator_preserves_real_filed_number(self):
        shared = {"Shared Airline Designator Code": "ZZ"}
        row = flights(shared)[0]
        self.assertEqual((row["airline"], row["number"]), ("ZZ", "XY7"))
        items = flights(shared, {"Carrier Code": "ZZ", "Days Of Operation": "123"})
        self.assertEqual(
            [(f["number"], f["days"]) for f in items], [("XY7", "4567"), ("ZZ7", "123")]
        )

    def test_do_not_collapse_distinct_simultaneous_services(self):
        items = flights({}, {"Operational Suffix": "a"}, {"Service Number": "101"})
        self.assertCountEqual([f["number"] for f in items], ["XY7", "XY7A", "XY101"])

    def test_carrier_map_requires_explicit_resolution(self):
        with self.assertRaisesRegex(ValueError, "carrier-map"):
            flights({"Carrier Code": "XYZ"})
        with self.assertRaisesRegex(ValueError, "no designator"):
            flights({"Shared Airline Designator Name": "Example Airline"})
        flight = flights({"Carrier Code": "XYZ"}, carrier_map={"XYZ": "9A"})[0]
        self.assertEqual((flight["airline"], flight["number"]), ("9A", "9A7"))

    def test_window_and_departure_local_days(self):
        result = flights(
            {
                "Effective From Date": "20261216",
                "Effective To Date": "20261219",
                "Days Of Operation": "1 3.5-6 7",
                "Arrival Day": "P",
            },
            {"Effective From Date": "20261221", "Service Number": "9"},
            {"Effective To Date": "20261213", "Service Number": "10"},
            {"Effective To Date": "20261215", "Days Of Operation": "7", "Service Number": "11"},
        )
        self.assertEqual(len(result), 1)
        self.assertEqual((result[0]["days"], result[0]["arrivalDay"]), ("356", -1))

    def test_open_end_and_year_boundary(self):
        monday = date(2040, 12, 31)
        rows = csv_source({"Effective To Date": "20380101", "Arrival Day": "2"})
        item = convert(rows, monday)["routes"][0]["flights"][0]
        self.assertEqual((item["days"], item["arrivalDay"]), ("1234567", 2))

    def test_seasonal_clock_change_keeps_local_schedule(self):
        rows = csv_source(
            {"Effective From Date": "20260301", "Effective To Date": "20260328"},
            {"Effective From Date": "20260329", "Arrival Time": "0942"},
        )
        variants = convert(rows, date(2026, 3, 23))["routes"][0]["flights"]
        self.assertEqual(
            [(row["days"], row["departs"], row["arrives"]) for row in variants],
            [("123456", "00:25", "08:42"), ("7", "00:25", "09:42")],
        )

    def test_same_week_variants_and_exact_overlap(self):
        rows = [
            {"Days Of Operation": "13", "Arrival Day": "1"},
            {"Days Of Operation": "35", "Arrival Day": "1", "Service Number": "7"},
            {"Days Of Operation": "24", "Specific Equipment Type ICAO": "A359"},
            {"Days Of Operation": "67", "Departure Time": "2359", "Arrival Day": "1"},
        ]
        counts = Counter()
        items = flights(*rows, counts=counts)
        self.assertEqual(items, flights(*reversed(rows)))
        self.assertEqual([row["days"] for row in items], ["135", "24", "67"])
        self.assertEqual(counts["departures"], 7)
        self.assertEqual(counts["repeated_instances"], 1)

    def test_unknown_equipment_and_times_stay_unknown(self):
        counts = Counter()
        item = flights(
            {"Departure Time": "", "Arrival Time": "", "Specific Equipment Type ICAO": ""},
            counts=counts,
        )[0]
        self.assertEqual(item, {"airline": "XY", "number": "XY7", "days": "1234567", "type": ""})
        self.assertEqual(counts["missing_departure_time"], 7)
        self.assertEqual(counts["missing_aircraft"], 7)

    def test_direction_and_complete(self):
        source = csv_source({}, {"Departure Port Code": "BBB", "Arrival Port Code": "AAA"})
        routes = convert(source, MONDAY, complete=True)["routes"]
        self.assertEqual([(r["from"], r["to"]) for r in routes], [("AAA", "BBB"), ("BBB", "AAA")])
        self.assertTrue(all(route["complete"] for route in routes))

    def test_refuse_unresolved_same_day_conflict(self):
        with self.assertRaisesRegex(ValueError, "line 3: Conflicting"):
            flights({}, {"Days Of Operation": "1", "Departure Time": "1535"})

    def test_conflicting_duplicate_references(self):
        operator = {"Operating/Non-Operating Marker": "O", "Duplicate Services": "AA20"}
        with self.assertRaisesRegex(ValueError, "Two operators"):
            flights(operator, operator | {"Service Number": "8"})
        with self.assertRaisesRegex(ValueError, "Conflicting operating"):
            flights(
                operator,
                operator
                | {"Carrier Code": "AA", "Service Number": "20", "Duplicate Services": "XY7"},
            )

    def test_malformed_or_missing_values_raise_with_line(self):
        for field, value in [
            ("Service Type", ""),
            ("Service Number", ""),
            ("Service Number", "901A"),
            ("Operating/Non-Operating Marker", "?"),
            ("Comment 010/050", "015"),
            ("Arrival Day", "3"),
            ("Departure Time", "2400"),
            ("Arrival Time", "0160"),
            ("Days Of Operation", ""),
            ("Days Of Operation", "1111111"),
            ("Days Of Operation", "0"),
            ("Effective From Date", "20260231"),
            ("Effective To Date", "20250101"),
            ("Effective To Date", ""),
            ("Stops", ""),
            ("Intermediate Ports", "BBB"),
            ("Restriction", "?"),
            ("Departure Port Code", "ZSPD"),
        ]:
            with (
                self.subTest(field=field, value=value),
                self.assertRaisesRegex(ValueError, "line 2:"),
            ):
                flights({field: value})

    def test_fail_for_missing_columns_and_wrong_weekday(self):
        with self.assertRaisesRegex(ValueError, "Ghost Flight"):
            convert(csv_source({}, fields=[c for c in ROW if c != "Ghost Flight"]), MONDAY)
        with self.assertRaisesRegex(ValueError, "Monday"):
            convert(csv_source({}), date(2026, 12, 15))

    def test_headerless_53_column_layout(self):
        fields = [""] * 53
        for pos, value in {
            1: "XY",
            3: "7",
            5: "AAA",
            10: "BBB",
            15: "0025",
            16: "0842",
            17: "0",
            19: "1234567",
            20: "20261214",
            21: "20261220",
            22: "0",
            24: "32Q",
            25: "A21N",
            27: "S",
            38: "010",
            39: "O",
            41: "AB1004",
        }.items():
            fields[pos - 1] = value
        data = convert(io.StringIO("|".join(fields)), MONDAY, headerless=True, delimiter="|")
        self.assertEqual(data["routes"][0]["flights"], flights({}))
        with self.assertRaisesRegex(ValueError, "53 columns"):
            convert(io.StringIO(",".join(fields[:-1])), MONDAY, headerless=True)

    def test_cli_and_failure_preserves_previous_output(self):
        with TemporaryDirectory() as base, redirect_stderr(io.StringIO()):
            source = Path(base) / "synthetic.csv"
            output = Path(base) / "out" / "schedules.json"
            mapping = Path(base) / "codes.json"
            mapping.write_text('{"XYZ":"XY"}', encoding="utf-8")
            source.write_text(csv_source({"Carrier Code": "XYZ"}).read(), encoding="utf-8-sig")
            args = [
                str(source),
                "--week",
                "2026-12-14",
                "--output",
                str(output),
                "--complete",
                "--carrier-map",
                str(mapping),
            ]
            main(args)
            before = output.read_bytes()
            self.assertEqual(json.loads(before)["routes"][0]["flights"], flights({}))
            source.write_text(csv_source({"Service Type": "F"}).read(), encoding="utf-8")
            with self.assertRaises(SystemExit):
                main(args)
            with patch("json.dump", side_effect=OSError("full")), self.assertRaises(OSError):
                write_snapshot(output, {})
            self.assertEqual(output.read_bytes(), before)
            self.assertEqual(list(output.parent.iterdir()), [output])

    def test_cli_through_flag_and_protect_inputs(self):
        with TemporaryDirectory() as base, redirect_stderr(io.StringIO()):
            source = Path(base) / "synthetic.tsv"
            output = Path(base) / "schedules.json"
            source.write_text(csv_source(THROUGH, delimiter="\t").read(), encoding="utf-8")
            args = [
                str(source),
                "--week",
                "2026-12-14",
                "--include-through",
                "--delimiter",
                "tab",
                "--output",
            ]
            before = source.read_bytes()
            with self.assertRaises(SystemExit):
                main([*args, str(source)])
            self.assertEqual(source.read_bytes(), before)
            main([*args, str(output)])
            flight = json.loads(output.read_bytes())["routes"][0]["flights"][0]
            self.assertEqual(flight["via"], ["BBB"])


if __name__ == "__main__":
    unittest.main()
