"""Validate mode inference, operator attribution and CSV publication."""

from __future__ import annotations

import csv
import importlib.util
import json
import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

spec = importlib.util.spec_from_file_location(
    "us_ontime", Path(__file__).with_name("build.py")
)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class OutputTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)
        (self.path / "period.json").write_text(json.dumps(build.META), encoding="utf8")

    def validate(self, *rows):
        with (self.path / "weekly.csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.writer(f)
            writer.writerow(build.HEADER)
            writer.writerows(rows)
        return build.check(self.path)

    def test_empty_fields_stay_aligned(self):
        stats = self.validate(
            ["JFK", "LAX", "OO", "DL777", "13", "", "08:00|", "5|3", "11:00|", "0|"]
        )
        self.assertEqual(stats["timed"], 1)
        self.assertEqual(stats["identified"], 0)
        self.assertEqual(stats["departures"], 2)

    def test_reject_invalid_weekday_evidence(self):
        for support in ["2", "9", "3|4"]:
            with self.subTest(support=support), self.assertRaises(ValueError):
                self.validate(
                    [
                        "JFK",
                        "LAX",
                        "AA",
                        "AA10",
                        "1",
                        "A320",
                        "08:00",
                        support,
                        "11:00",
                        "0",
                    ]
                )

    def test_reject_orphan_clocks_and_incomplete_departures(self):
        for t0, t1, offset in [
            ("25:00", "11:00", "0"),
            ("08:00", "11:00", ""),
            ("", "11:00", "0"),
        ]:
            with (
                self.subTest(t0=t0, t1=t1, offset=offset),
                self.assertRaises(ValueError),
            ):
                self.validate(
                    ["JFK", "LAX", "AA", "AA10", "1", "A320", t0, "3", t1, offset]
                )

    def test_reject_duplicate_ticket(self):
        with self.assertRaises(ValueError):
            self.validate(
                ["JFK", "LAX", "AA", "AA10", "1", "A320", "08:00", "3", "11:00", "0"],
                ["JFK", "LAX", "OO", "AA10", "1", "", "08:00", "4", "11:00", "0"],
            )

    def test_reject_archive_change(self):
        with self.assertRaises(ValueError):
            build.verify(self.path / "period.json", "0" * 64)


@unittest.skipUnless(
    importlib.util.find_spec("duckdb"),
    "Install the pinned data dependencies for SQL tests",
)
class InferenceTests(unittest.TestCase):
    def setUp(self):
        import duckdb

        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.parquet = self.path / "aircraft.parquet"
        self.db.execute("SET VARIABLE output_file = ?", [str(self.parquet)])
        self.db.execute("""
        COPY (SELECT * FROM (VALUES
            ('N101AA','A320','DAL','abc001'),('N101AB','A321','DAL','abc002'),
            ('N101AC','E75L','SKW','abc003'),('N101AD','A321','DAL','abc004'),
            ('N101AD','B737','DAL','abc004')
        ) AS x(Reg,AC_Type,Airline,ICAO_Hex) CROSS JOIN range(4))
        TO (getvariable('output_file')) (FORMAT PARQUET)
        """)
        self.raw = self.path / "data.csv"

    def write_rows(self, duplicate=False):
        headers = [
            "FlightDate",
            "DayOfWeek",
            "IATA_Code_Marketing_Airline",
            "Flight_Number_Marketing_Airline",
            "IATA_Code_Operating_Airline",
            "DOT_ID_Operating_Airline",
            "Flight_Number_Operating_Airline",
            "Origin",
            "Dest",
            "CRSDepTime",
            "CRSArrTime",
            "CRSElapsedTime",
            "Cancelled",
            "Diverted",
            "Tail_Number",
            "WheelsOff",
            "WheelsOn",
        ]
        with self.raw.open("w", newline="", encoding="utf8") as out:
            writer = csv.writer(out)
            writer.writerow(headers)
            for i in range(56):
                day = build.FIRST + timedelta(days=i)
                dow = day.isoweekday()
                wk = i // 7
                marketed = "100"
                operator = "DL"
                op_num = "100"
                tail = "N101AA"
                depart, arrive = "0830", "1136"
                if dow == 1 and wk >= 4:
                    tail = "N101AB"
                if dow == 2 and wk >= 4:
                    depart, arrive = "1510", "1816"
                if dow == 4:
                    operator, op_num, tail = "OO", "2345", "N101AC"
                if dow == 5:
                    tail = "N101AD"
                if dow == 7:
                    depart, arrive = "2330", "0236"
                cancel = int((dow == 3 and wk == 0) or (dow == 6 and wk >= 5))
                divert = int(dow == 3 and wk == 1)
                row = [
                    day,
                    dow,
                    "DL",
                    marketed,
                    operator,
                    1 if operator == "DL" else 2,
                    op_num,
                    "JFK",
                    "LAX",
                    depart,
                    arrive,
                    366,
                    cancel,
                    divert,
                    tail,
                    "0901",
                    "1126",
                ]
                writer.writerow(row)
                if duplicate and i == 0:
                    row[3] = "101"
                    writer.writerow(row)

    def test_historical_crs(self):
        self.write_rows()
        # Include a cancelled flight, a diversion and an anomalous elapsed
        # time. Only the completed and consistent records should survive.
        with self.raw.open("r", encoding="utf8", newline="") as stream:
            rows = list(csv.reader(stream))
        week = (build.HISTORICAL - build.FIRST).days + 1
        rows[week][12] = "1"
        rows[week + 1][13] = "1"
        rows[week + 2][11] = "400"
        rows[week + 5][16] = ""
        with self.raw.open("w", encoding="utf8", newline="") as out:
            csv.writer(out).writerows(rows)
        # Preserve coverage for the sixth day despite missing arrival evidence.
        with self.raw.open("a", encoding="utf8", newline="") as out:
            second = rows[week + 5][:]
            second[3] = second[6] = "101"
            second[16] = "1130"
            csv.writer(out).writerow(second)
        build.calculate(self.db, [self.raw], self.parquet, historical=True)
        build.export_history(self.db, self.path)
        self.assertEqual(build.check(self.path, historical=True)["departures"], 4)
        self.assertFalse((self.path / "weekly.csv").exists())
        with (self.path / "historical.csv").open(encoding="utf8") as stream:
            result = {r["days"]: r for r in csv.DictReader(stream)}
        self.assertEqual(set(result), {"4", "5", "6", "7"})
        self.assertEqual(result["4"]["number"], "DL100")
        self.assertEqual(result["4"]["operatingNumber"], "OO2345")
        self.assertEqual(result["4"]["type"], "E75L")
        self.assertEqual(result["5"]["type"], "")
        self.assertEqual(result["6"]["number"], "DL101")
        self.assertEqual(result["7"]["departs"], "23:30")
        self.assertEqual(result["7"]["arrives"], "02:36")
        self.assertEqual(result["7"]["arrivalDay"], "1")
        self.assertTrue(all(r["support"] == "1" for r in result.values()))

    def test_recurrence(self):
        self.write_rows()
        build.calculate(self.db, [self.raw], self.parquet)
        result = self.db.execute(
            "SELECT dow,operator,number,support,type,departure,arrival,offset_day FROM estimates ORDER BY dow"
        ).fetchall()
        self.assertEqual(
            result,
            [
                (1, "DL", "DL100", 8, "", "08:30", "11:36", "0"),
                (2, "DL", "DL100", 8, "A320", "", "", ""),
                (3, "DL", "DL100", 6, "A320", "08:30", "11:36", "0"),
                (4, "OO", "DL100", 8, "E75L", "08:30", "11:36", "0"),
                (5, "DL", "DL100", 8, "", "08:30", "11:36", "0"),
                (7, "DL", "DL100", 8, "A320", "23:30", "02:36", "1"),
            ],
        )
        build.export(self.db, self.path)
        self.assertEqual(build.check(self.path)["departures"], 6)

    def test_operating_duplicate(self):
        self.write_rows(duplicate=True)
        with self.assertRaisesRegex(ValueError, "operating flight"):
            build.calculate(self.db, [self.raw], self.parquet)


if __name__ == "__main__":
    unittest.main()
