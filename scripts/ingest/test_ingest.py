"""Synthetic, network-free checks for the weekly timetable adapter."""

import gzip
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import ingest
else:
    import ingest

MONDAY = date(2026, 12, 14)
EXAMPLES = Path(__file__).parent / "examples"


def row(**changes):
    return {
        "from": "AAA",
        "to": "BBB",
        "service": "scheduled_passenger",
        "role": "operating",
        "bookable": True,
        "airline": "X1",
        "number": "X111",
        "date": "2026-12-14",
        "sourceTitle": "Test source",
        "sourceUrl": "https://example.invalid/test",
        **changes,
    }


def recurring(**changes):
    r = row(start="2026-12-01", end="2026-12-31", days="1234567")
    r.pop("date")
    return {**r, **changes}


def weekly(complete=True):
    return {
        "week": "2026-12-14",
        "sources": {"feed": {"title": "Synthetic", "url": "https://example.invalid/weekly"}},
        "routes": [
            {
                "from": "AAA",
                "to": "BBB",
                "sources": ["feed"],
                "complete": complete,
                "flights": [{"airline": "X1", "number": "X111", "days": "1", "type": "A20N"}],
            }
        ],
    }


def run_rows(*records):
    batch = ingest.Batch(MONDAY)
    batch.rows(enumerate(records, 1))
    return batch.finish(), batch.counts


def flights(*records):
    return run_rows(*records)[0]["routes"][0]["flights"]


class ServiceTests(unittest.TestCase):
    def test_local_dates_and_boundaries(self):
        data, summary = run_rows(
            recurring(days="1357", start="2026-12-16", end="2026-12-18", departs="00:01"),
            row(number="X112", date="2026-12-20", departs="23:59", arrivalDay=1),
            row(date="2026-12-13"),
            row(date="2026-12-21"),
        )
        actual = data["routes"][0]["flights"]
        self.assertEqual([f["days"] for f in actual], ["35", "7"])
        self.assertEqual(actual[-1]["arrivalDay"], 1)
        self.assertEqual(summary["outside_week"], 2)
        self.assertEqual(summary["departures"], 3)

    def test_invalid_monday_dates_and_weekdays(self):
        with self.assertRaisesRegex(ValueError, "Monday"):
            ingest.Batch(date(2026, 12, 13))
        for record in (
            row(date="2026-02-29"),
            row(date="20261214"),
            row(days="1"),
            recurring(start="2027-01-01"),
            recurring(days="0"),
            recurring(days="11"),
            recurring(days="42"),
            recurring(days=12345),
        ):
            with self.subTest(record=record), self.assertRaises(ValueError):
                run_rows(record)

    def test_passenger_policy_and_statistics(self):
        data, summary = run_rows(
            row(),
            row(service="cargo"),
            row(service="charter"),
            row(service="extra"),
            row(service="other"),
            row(role="marketing"),
            row(bookable=False),
        )
        self.assertEqual(summary["other_services"], 4)
        self.assertEqual(summary["marketing"], 1)
        self.assertEqual(summary["restricted"], 1)
        self.assertEqual(summary["missing_time"], 1)
        self.assertEqual(summary["missing_type"], 1)
        item = data["routes"][0]["flights"][0]
        self.assertEqual(item["type"], "")
        self.assertNotIn("departs", item)
        self.assertFalse(data["routes"][0]["complete"])

    def test_no_eligible_flights_fails(self):
        with self.assertRaisesRegex(ValueError, "No eligible"):
            run_rows(row(service="cargo"), recurring(end="2026-12-13"))

    def test_unknown_and_malformed_values_fail_closed(self):
        for change in (
            {"service": "maybe"},
            {"role": "maybe"},
            {"bookable": "false"},
            {"airline": "123"},
            {"type": "A-350"},
            {"body": "jet"},
            {"departs": "24:00"},
            {"arrives": "9:30"},
            {"arrivalDay": False},
            {"arrivalDay": 4},
            {"number": "X1000"},
            {"to": "AAA"},
            {"to": "L12"},
            {"arrival_day": 1},
            {"sourceUrl": "javascript:alert(0)"},
            {"sourceUrl": "https://name:pw@example.invalid/test"},
            {"sourceUrl": "https://example.invalid/?api-key=SYNTHETIC"},
            {"sourceUrl": "https://example.invalid/?X-Amz-Signature=SYNTHETIC"},
            {"sourceTitle": " "},
            {"quality": "inferred"},
            {"asOf": "2026-13-02"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                run_rows(row(**change))

    def test_airport_catalog_checks_stops(self):
        batch = ingest.Batch(MONDAY, {"AAA", "BBB"})
        with self.assertRaisesRegex(ValueError, "CCC"):
            batch.rows([(1, row(via=["CCC"]))])

    def test_invalid_stops(self):
        for change in (
            {"stops": 1},
            {"stops": True},
            {"via": "CCC"},
            {"via": ["AAA"]},
            {"via": ["CCC", "CCC"]},
            {"via": ["CCC"], "stops": 0},
            {"via": ["ccc"]},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                run_rows(row(**change))

    def test_through_service_and_independently_sold_sectors(self):
        first = row(departs="23:55")
        second = row(**{"from": "BBB", "to": "CCC", "date": "2026-12-15"})
        trip = row(to="CCC", via=["BBB"], stops=1, departs="23:55", arrivalDay=1)
        _, separate = run_rows(first, second)
        self.assertEqual(separate["routes"], 2)
        self.assertEqual(separate["through_instances"], 0)
        data, summary = run_rows(first, second, trip)
        self.assertEqual(summary["departures"], 2)
        self.assertEqual(summary["route_instances"], 3)
        self.assertEqual(summary["through_instances"], 1)
        self.assertEqual(data["routes"][1]["flights"][0]["via"], ["BBB"])
        self.assertEqual(data["routes"][2]["flights"][0]["days"], "2")
        _, only = run_rows(trip)
        self.assertEqual(only["routes"], 1)

    def test_first_sector_conflicts(self):
        first = row(departs="23:55", type="B789")
        for change in ({"departs": "23:35"}, {"airline": "Y2"}, {"type": "B788"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Conflicting"):
                run_rows(first, row(to="CCC", via=["BBB"], **change))

    def test_shared_carrier_and_date_line(self):
        item = flights(row(airline="B2", number="X1001A", arrivalDay=-1))[0]
        self.assertEqual(
            item, {"airline": "B2", "number": "X11A", "days": "1", "type": "", "arrivalDay": -1}
        )

    def test_split_week_partially_overlapping(self):
        data, summary = run_rows(
            recurring(days="135"), recurring(days="357"), recurring(days="246", type="E190")
        )
        self.assertEqual(summary["duplicates"], 2)
        self.assertEqual(summary["departures"], 7)
        self.assertEqual([f["days"] for f in data["routes"][0]["flights"]], ["1357", "246"])

    def test_complementary_sources_are_order_independent(self):
        a = row(arrivalDay=0, number="X10011", quality="licensed", asOf="2026-12-13", body="unknown")
        b = row(departs="12:15", type="A320", sourceTitle="Second", quality="official")
        one, counts = run_rows(a, b)
        two, _ = run_rows(b, a)
        self.assertEqual(one, two)
        self.assertEqual(counts["duplicates"], 1)
        self.assertEqual(counts["sources"], 2)
        self.assertEqual({s["quality"] for s in one["sources"].values()}, {"official", "licensed"})
        flight = one["routes"][0]["flights"][0]
        self.assertEqual(flight["type"], "A320")
        self.assertEqual(flight["arrivalDay"], 0)
        self.assertEqual(flight["departs"], "12:15")

    def test_identical_times_different_numbers_are_distinct(self):
        _, summary = run_rows(row(departs="12:55"), row(number="X112", departs="12:55"))
        self.assertEqual(summary["departures"], 2)

    def test_operating_conflicts(self):
        original = row(departs="08:30", arrives="09:50", type="A320", arrivalDay=0, body="narrow")
        for change in (
            {"airline": "Y2"},
            {"type": "A319"},
            {"via": ["CCC"]},
            {"departs": "08:31"},
            {"arrives": "09:51"},
            {"arrivalDay": 1},
            {"body": "wide"},
        ):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "conflicting"):
                run_rows(original, row(**change))

    def test_coverage_flags_are_file_scoped(self):
        with self.assertRaisesRegex(ValueError, "Mixed coverage"):
            run_rows(row(complete=True), row(number="X199"))
        batch = ingest.Batch(MONDAY)
        batch.schedule(weekly())
        batch.rows([(1, row(number="X199"))])
        with self.assertRaisesRegex(ValueError, "complete source"):
            batch.finish()

    def test_complete_zero_survives(self):
        obj = weekly()
        obj["routes"][0]["flights"] = []
        batch = ingest.Batch(MONDAY)
        batch.schedule(obj)
        out = batch.finish()
        self.assertTrue(out["routes"][0]["complete"])
        self.assertEqual(out["routes"][0]["flights"], [])

    def test_canonical_week_must_match(self):
        batch = ingest.Batch(MONDAY)
        with self.assertRaisesRegex(ValueError, "different week"):
            batch.schedule({**weekly(), "week": "2026-12-07"})

    def test_missing_or_invalid_source_refs(self):
        for refs in (["absent"], [], "feed"):
            obj = weekly()
            obj["routes"][0]["sources"] = refs
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                ingest.Batch(MONDAY).schedule(obj)

    def test_source_names_are_local_to_each_feed(self):
        batch = ingest.Batch(MONDAY)
        batch.schedule(weekly())
        second = weekly()
        second["sources"]["feed"]["title"] = "Different local source"
        batch.schedule(second)
        out = batch.finish()
        self.assertEqual(len(out["sources"]), 2)
        self.assertEqual(len(out["routes"][0]["sources"]), 2)
        self.assertEqual(batch.counts["duplicates"], 1)
        again = ingest.Batch(MONDAY)
        again.schedule(out)
        self.assertEqual(out, again.finish())


class InputTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)

    def test_synthetic_directory_and_explicit_file_dedup(self):
        paths = ingest.inputs([EXAMPLES, EXAMPLES / "synthetic.csv"])
        self.assertEqual(len(paths), 3)
        out = io.StringIO()
        with redirect_stdout(out):
            ingest.main([str(EXAMPLES), "--week", "2026-12-14", "--check"])
        stats = json.loads(out.getvalue())
        self.assertEqual(stats["files"], 3)
        self.assertEqual(stats["route_instances"], 13)
        self.assertEqual(stats["departures"], 10)
        self.assertEqual(stats["duplicates"], 1)

    def test_gzip_bom_and_jsonl(self):
        batch = ingest.Batch(MONDAY)
        for path in ingest.inputs([EXAMPLES]):
            name = path.name.replace(".ndjson", ".jsonl") + ".gz"
            target = self.path / name
            target.write_bytes(gzip.compress(b"\xef\xbb\xbf" + path.read_bytes()))
            batch.read(target)
        batch.finish()
        self.assertEqual(batch.counts["route_instances"], 13)

    def test_bad_input_errors_show_location(self):
        for name, text in (
            ("bad.csv", "from,from\nAAA,BBB\n"),
            ("bad.csv", "from,to\nAAA,BBB,CCC\n"),
            ("bad.ndjson", '{"from":"AAA","from":"BBB"}\n'),
            ("bad.ndjson", "{}\n"),
            ("bad.json", '{"week":"x","week":"y"}\n'),
            ("bad.csv.gz", "invalid gzip"),
        ):
            target = self.path / name
            target.write_text(text, encoding="utf-8")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                ingest.Batch(MONDAY).read(target)

    def test_cli_stages_outside_web_root_and_preserves_previous_on_conflict(self):
        output = self.path / "snapshots" / "schedules.json"
        base = [str(EXAMPLES), "--week", "2026-12-14", "--output", str(output)]
        with (
            patch.object(ingest, "ROOT", self.path / "web"),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            ingest.main(base)
            previous = output.read_bytes()
            self.assertEqual(json.loads(previous)["week"], "2026-12-14")
            conflict = self.path / "new.ndjson"
            conflict.write_text(json.dumps(row(number="X1100", departs="00:01")), encoding="utf-8")
            with self.assertRaises(SystemExit):
                ingest.main([str(conflict), *base])
            self.assertEqual(previous, output.read_bytes())
            with self.assertRaises(SystemExit):
                ingest.main([*base[:-1], str(self.path / "web" / "public" / "leak.json")])
            with self.assertRaises(SystemExit):
                ingest.main([*base[:-1], str(EXAMPLES / "synthetic.csv")])


if __name__ == "__main__":
    unittest.main()
