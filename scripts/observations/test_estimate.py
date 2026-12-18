"""Small, offline fixtures exercise the multi-week estimator independently of the CSV."""

from datetime import timedelta
import unittest

import duckdb

from estimate import HERE, START


class EstimateTests(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("SET VARIABLE first_monday = ?", [START])
        self.db.execute(
            """
            CREATE TABLE network AS SELECT 'AAA' AS origin, 'BBB' AS destination;
            CREATE TABLE screened (
                origin VARCHAR, destination VARCHAR, airline VARCHAR, callsign VARCHAR,
                local_day DATE, weekday INTEGER, equipment VARCHAR, departure VARCHAR,
                near0 BOOLEAN, near1 BOOLEAN, fragment BOOLEAN
            )
            """
        )

    def add(self, call, week, weekday=1, aircraft="A320", time="12:00",
            destination="BBB", fragment=False):
        when = START + timedelta(weeks=week, days=weekday - 1)
        self.db.execute(
            "INSERT INTO screened VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("AAA", destination, call[:3], call, when, weekday, aircraft, time,
             time is not None, True, fragment),
        )

    def result(self):
        self.db.execute((HERE / "estimate.sql").read_text(encoding="utf8"))
        return self.db.execute(
            """
            SELECT callsign, weekday, support, equipment, departure FROM estimates
            ORDER BY callsign, weekday
            """
        ).fetchall()

    def test_time_consensus_and_type_tiebreak(self):
        times = ["10:00", "10:05", "10:07", "10:08", "10:09", "10:11", "10:14", "17:50"]
        for week, value in enumerate(times):
            self.add("AAA1", week, aircraft="A320" if week < 4 else "A321", time=value)
            self.add("BBB2", week, time="23:55" if week < 4 else "00:05")
            self.add("CCC3", week, time="05:20" if week in (6, 7) else None)
        self.assertEqual(
            self.result(),
            [
                ("AAA1", 1, 8, "A321", "10:09"),
                ("BBB2", 1, 8, "A320", None),
                ("CCC3", 1, 8, "A320", None),
            ],
        )

    def test_weekday_recurrence_recency_and_network(self):
        for week in range(8):
            self.add("AAA1", week, weekday=week % 7 + 1)
            self.add("BBB2", week, destination="CCC")
            self.add("CCC3", week, fragment=True)
            if week < 5:
                self.add("DDD4", week)
        self.assertEqual(self.result(), [])

    def test_operator_median_limits_weak_weekdays(self):
        for week in range(8):
            self.add("AAA1", week, weekday=1)
            if week in (0, 2, 4, 6):
                self.add("AAA2", week, weekday=2)
            if week in (1, 3, 7):
                self.add("AAA3", week, weekday=3)
            if week in (0, 1, 2, 3, 7):
                self.add("BBB1", week, weekday=1)
            if week in (3, 4, 5, 6, 7):
                self.add("BBB2", week, weekday=2)
        # AAA has a median of two and a weak third day. BBB is seen on two
        # distinct weekdays at least five times each despite a median of one.
        self.assertEqual(
            self.result(),
            [
                ("AAA1", 1, 8, "A320", "12:00"),
                ("AAA2", 2, 4, "A320", "12:00"),
                ("BBB1", 1, 5, "A320", "12:00"),
                ("BBB2", 2, 5, "A320", "12:00"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
