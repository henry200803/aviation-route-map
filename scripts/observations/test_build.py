"""Regression checks for the sampling rules. The fixtures stay in a temporary folder."""

from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest

import duckdb

HERE = Path(__file__).resolve().parent


class SamplingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        db = self.db = duckdb.connect()
        self.addCleanup(db.close)
        ops = folder / "test-operators.csv"
        ops.write_text("icao\nAAA\nJAL\n", encoding="utf8")
        db.execute("SET VARIABLE carriers_file = ?", [str(ops)])
        db.execute("SET VARIABLE source_file = ?", [str(folder / "tracks.parquet")])
        db.execute("SET VARIABLE monday = DATE '2026-09-21'")
        db.execute(
            """
            CREATE TABLE airports AS SELECT * FROM (VALUES
                ('ABCD', 'AAA', 0, 0, 0, 'Asia/Shanghai'),
                ('EFGH', 'BBB', 0, 10, 0, 'Etc/UTC')
            ) AS a(icao, iata, lat, lon, field_ft, tz);
            CREATE TABLE raw (
                ICAO_Hex VARCHAR, Reg VARCHAR, Airline VARCHAR, Callsign VARCHAR,
                AC_Type VARCHAR, AC_Type_Detailed VARCHAR,
                Track_Origin_Lat VARCHAR, Track_Origin_Lon VARCHAR, Track_Origin_FL_Ft VARCHAR,
                Track_Destination_Lat VARCHAR, Track_Destination_Lon VARCHAR,
                Track_Destination_FL_Ft VARCHAR, Track_Origin_DateTime_UTC VARCHAR,
                Track_Destination_DateTime_UTC VARCHAR, Track_Origin_ApplicableAirports VARCHAR,
                Track_Destination_ApplicableAirports VARCHAR, Route_Validation_Based_on_Callsign VARCHAR
            )
            """
        )

    def add(self, call, weeks, *, dep="17:10", first=0, last=10, equipment="A320", detail="-"):
        for week in weeks:
            t = datetime.fromisoformat("2026-09-20T" + dep) + timedelta(weeks=week)
            anchor0 = first == 0
            anchor1 = last == 10
            self.db.execute(
                "INSERT INTO raw VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    call, call, call[:3], call, equipment, detail,
                    "0", str(first), "ground" if anchor0 else "30000",
                    "0", str(last), "ground" if anchor1 else "30000",
                    str(t) if first is not None else "-",
                    str(t + timedelta(minutes=85)) if last is not None else "-",
                    "['ABCD']" if anchor0 else "[]", "['EFGH']" if anchor1 else "[]",
                    "ABCD-EFGH",
                ),
            )

    def sample(self):
        db = self.db
        db.execute("COPY raw TO (getvariable('source_file')) (FORMAT PARQUET)")
        for stage in ("candidates", "locations", "weekly"):
            db.execute((HERE / f"{stage}.sql").read_text(encoding="utf8"))
        return db.execute(
            "SELECT callsign, weekday, departure, equipment FROM sample ORDER BY callsign"
        ).fetchall()

    def test_local_date_recurring_call_and_deduplication(self):
        self.add("AAA101", [-4, -2, 0, 0])
        self.add("AAA102", [-1, 0])
        self.add("AAA103", [-3, -2, -1, 0], first=1, last=9)
        self.add("AAA104", [-3, -2, 0], first=1, last=9)
        # An airborne first point at 00:10 local cannot establish a unique day.
        self.add("AAA105", [-3, -2, -1, 0], first=1, dep="16:10")
        self.assertEqual(
            self.sample(),
            [("AAA101", 1, "01:10", "A320"), ("AAA103", 1, None, "A320")],
        )

    def test_freight_and_ambiguous_variants(self):
        repeats = [-3, -2, -1, 0]
        self.add("AAA100", repeats, equipment="B77L", detail="777 200LR")
        self.add("AAA101", repeats, equipment="B77L", detail="777 F")
        self.add("AAA102", repeats, equipment="B77L", detail="-")
        self.add("AAA103", repeats, equipment="A332", detail="A330 243F")
        self.add("AAA104", repeats, equipment="B738", detail="737NG 84PBCF/W")
        self.add("JAL6721", repeats, equipment="B763", detail="767 346ER")
        self.add("FDX001", repeats)
        self.assertEqual(self.sample(), [("AAA100", 1, "01:10", "B77L")])

    def test_fragments_require_history_and_an_unambiguous_day(self):
        for call in ("AAA201", "AAA202", "AAA203"):
            self.add(call, [-2, -1])
        self.add("AAA201", [0], last=None)
        self.add("AAA202", [0], first=None, dep="23:10")
        self.add("AAA203", [0], first=None)
        self.add("AAA204", [-4, -3, -2, -1, 0], first=None, dep="23:10")
        self.add("AAA205", [-4, -3, -2, -1, 0], first=9, last=1, dep="23:10")
        self.assertEqual(
            self.sample(),
            [("AAA201", 1, "01:10", "A320"), ("AAA202", 1, None, "A320")],
        )


if __name__ == "__main__":
    unittest.main()
