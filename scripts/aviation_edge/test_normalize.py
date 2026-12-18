"""Synthetic local files only. No network, credentials, or provider records."""

import gzip
import io
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from datetime import UTC, date, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfoNotFoundError

if __package__:
    from . import normalize as adapter
else:
    import normalize as adapter

MONDAY = date(2026, 12, 14)
END = MONDAY + timedelta(days=6)


def sample(num="123", status="landed"):
    return {
        "type": "departure",
        "status": status,
        "flight": {"number": num, "iataNumber": f"x1{num}", "icaoNumber": f"xyz{num}"},
        "airline": {"name": "Synthetic Airlines", "iataCode": "x1", "icaoCode": "xyz"},
        "departure": {
            "iataCode": "aaa",
            "icaoCode": "zaaa",
            "scheduledTime": "2026-12-14t06:01:00.000",
            "actualTime": "2026-12-14t06:44:00.000",
            "actualRunway": "2026-12-14t06:47:00.000",
            "estimatedTime": "2026-12-14t06:31:00.000",
            "gate": "PRIVATE_VALUE",
        },
        "arrival": {
            "iataCode": "bbb",
            "icaoCode": "kbbb",
            "scheduledTime": "2026-12-13t22:15:00.000",
            "estimatedRunway": "2026-12-13t22:51:00.000",
            "terminal": "PRIVATE_VALUE",
        },
    }


def references():
    return adapter.References(
        {
            "AAA": {"icao": "ZAAA", "tz": "Asia/Shanghai"},
            "BBB": {"icao": "KBBB", "tz": "America/Los_Angeles"},
            "CCC": {"icao": "NZCC", "tz": "Pacific/Auckland"},
        },
        {"X1": {"XYZ"}, "NH": {"ANA"}, "QF": {"QFA", "QLK"}},
        {("AAA", "BBB")},
        {("BBB", "CCC")},
        set(),
        set(),
        "2026-12-18",
    )


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.refs = references()

    def candidate(self, row, mode="local"):
        return adapter.candidate(row, self.refs, MONDAY, END, mode)

    def test_uppercase_codes_and_wall_clock_only(self):
        for suffix in ("", "Z", "+00:00", "+08:00"):
            row = sample()
            row["departure"]["scheduledTime"] += suffix
            result = adapter.clean_row(self.candidate(row), "local")
            self.assertEqual((result["from"], result["to"], result["number"]), ("AAA", "BBB", "X1123"))
            self.assertEqual(
                (result["departs"], result["arrives"], result["arrivalDay"]), ("06:01", "22:15", -1)
            )
            self.assertEqual(result["type"], "")
            self.assertFalse(result["complete"])
            self.assertIn("partial", result["sourceTitle"])
            self.assertIn("landed", result["sourceTitle"])
            self.assertIn("inferred", result["sourceTitle"])
            self.assertNotIn("PRIVATE_VALUE", str(result))
            self.assertNotIn("06:44", str(result))
            self.assertNotIn("06:47", str(result))

    def test_explicit_utc_conversion_and_departure_day_filter(self):
        row = sample()
        row["departure"]["scheduledTime"] = "2026-12-13T23:30:00"
        row["arrival"]["scheduledTime"] = "2026-12-14T09:45:00Z"
        zones = {
            "Asia/Shanghai": timezone(timedelta(hours=8)),
            "America/Los_Angeles": timezone(timedelta(hours=-8)),
        }
        with self.assertRaisesRegex(adapter.Skip, "outside_dates"):
            self.candidate(row)
        with patch.object(adapter, "ZoneInfo", side_effect=zones.__getitem__):
            out = adapter.clean_row(self.candidate(row, "utc"), "utc")
        self.assertEqual(
            (out["date"], out["departs"], out["arrives"], out["arrivalDay"]),
            ("2026-12-14", "07:30", "01:45", 0),
        )

    def test_missing_iana_database_only_affects_utc(self):
        with patch.object(adapter, "ZoneInfo", side_effect=ZoneInfoNotFoundError()):
            self.candidate(sample())
            with self.assertRaisesRegex(ValueError, "IANA"):
                self.candidate(sample(), "utc")

    def test_last_local_day_is_included(self):
        row = sample()
        row["departure"]["scheduledTime"] = "2026-12-20t23:59:00.000"
        row["arrival"]["scheduledTime"] = "2026-12-21T03:15:00"
        self.assertEqual(self.candidate(row)[0], "2026-12-20")
        row["departure"]["scheduledTime"] = "2026-12-21t00:00:00.000"
        with self.assertRaisesRegex(adapter.Skip, "outside_dates"):
            self.candidate(row)

    def test_plans_are_opt_in_and_marked_separately(self):
        for status in ("active", "scheduled"):
            row = sample(status=status)
            del row["departure"]["actualTime"], row["departure"]["actualRunway"]
            with self.assertRaises(adapter.Skip):
                self.candidate(row)
            record = adapter.candidate(row, self.refs, MONDAY, END, "local", include_scheduled=True)
            standard = adapter.clean_row(record, "local")
            self.assertNotIn("evidence", standard)
            self.assertIn("plan", standard["sourceTitle"])
            self.assertEqual(adapter.clean_row(record, "local", True)["evidence"], "plan")
            row["isCancelled"] = True
            with self.assertRaises(adapter.Skip):
                adapter.candidate(row, self.refs, MONDAY, END, "local", include_scheduled=True)

    def test_no_actual_time_substitution(self):
        row = sample()
        del row["departure"]["scheduledTime"]
        with self.assertRaisesRegex(adapter.Skip, "missing_or_invalid_schedule"):
            self.candidate(row)
        row = sample()
        del row["arrival"]["scheduledTime"]
        row["arrival"]["actualTime"] = "2026-12-14T01:45:00"
        out = adapter.clean_row(self.candidate(row), "local")
        self.assertNotIn("arrives", out)
        self.assertNotIn("arrivalDay", out)

    def test_active_requires_actual_departure(self):
        row = sample(status="active")
        for field in ("actualTime", "actualRunway"):
            row = sample(status="active")
            del row["departure"][field]
            self.assertEqual(self.candidate(row)[-1], "departed")
        row["departure"]["actualTime"] = "2026-02-29t01:00:00.000"
        row["arrival"]["actualTime"] = "2026-12-14T02:30:00"
        with self.assertRaisesRegex(adapter.Skip, "active_without_departure"):
            self.candidate(row)

    def test_never_accept_other_status(self):
        for status in ("cancelled", "canceled", "unknown", "scheduled", "diverted", "incident", None):
            with self.subTest(status=status), self.assertRaises(adapter.Skip):
                self.candidate(sample(status=status))

    def test_non_null_codeshares_are_excluded_even_if_incomplete(self):
        row = sample()
        self.candidate(row)
        row["codeshared"] = None
        self.candidate(row)
        for marker in ({"flight": {"iataNumber": "X1123"}}, [], {}, True):
            with self.subTest(marker=marker), self.assertRaisesRegex(adapter.Skip, "marketing"):
                self.candidate({**row, "codeshared": marker})

    def test_route_must_be_supported_in_that_direction(self):
        row = sample()
        row["arrival"] = {"iataCode": "CCC"}
        with self.assertRaisesRegex(adapter.Skip, "unconfirmed_passenger_market"):
            self.candidate(row)
        row["departure"].update(iataCode="BBB", icaoCode="KBBB")
        self.candidate(row)
        row["arrival"] = {"iataCode": "AAA"}
        with self.assertRaisesRegex(adapter.Skip, "unconfirmed_passenger_market"):
            self.candidate(row)

    def test_unknown_duplicate_or_contradictory_airports(self):
        for place in (
            {"iataCode": "ZZZ"},
            {"iataCode": "AAA"},
            {"iataCode": "BBB", "icaoCode": "ZZZZ"},
        ):
            row = sample()
            row["arrival"] = place
            with self.subTest(place=place), self.assertRaises(adapter.Skip):
                self.candidate(row)

    def test_reject_unconfirmed_carriers_and_bad_numbers(self):
        row = sample()
        for iata, icao in (("FX", "FDX"), ("X1", "YYZ"), ("QF", "")):
            row["airline"].update(iataCode=iata, icaoCode=icao)
            with self.assertRaisesRegex(adapter.Skip, "unconfirmed_passenger_operator"):
                self.candidate(row)
        for info in (
            {"iataNumber": "QF231"},
            {"number": "234"},
            {"iataNumber": "X100", "number": "00"},
        ):
            row = sample()
            row["flight"].update(info)
            with self.assertRaises(adapter.Skip):
                self.candidate(row)

    def test_number_suffix_and_initial_zeroes(self):
        row = sample("001B")
        self.assertEqual(self.candidate(row)[3], "X11B")
        row["flight"] = {"number": 12}
        self.assertEqual(self.candidate(row)[3], "X112")

    def test_mixed_carrier_block_and_non_passenger_markers(self):
        row = sample("8507")
        row["airline"] = {"iataCode": "NH", "icaoCode": "ANA"}
        row["flight"]["iataNumber"] = "NH8507"
        with self.assertRaisesRegex(adapter.Skip, "mixed_number"):
            self.candidate(row)
        for changes in (
            {"serviceType": "F"},
            {"service": "charter"},
            {"bookable": False},
            {"isCargo": True},
            {"isCharter": True},
            {"via": ["CCC"]},
        ):
            with self.subTest(changes=changes), self.assertRaises(adapter.Skip):
                self.candidate({**sample(), **changes})
        row = sample()
        row["airline"]["name"] = "Example Cargo"
        with self.assertRaisesRegex(adapter.Skip, "excluded_operator_name"):
            self.candidate(row)

    def test_unknown_or_suspect_equipment(self):
        for aircraft in (
            {"icaoCode": "ZZZZ"},
            {"icaoCode": "B77L"},
            {"icaoCode": "B763"},
            {"icaoCode": "B738", "model": "737-800BCF"},
            {"iataCode": "77F"},
            {"name": "777 freighter"},
            "B777F",
        ):
            with self.subTest(aircraft=aircraft), self.assertRaises(adapter.Skip):
                self.candidate({**sample(), "aircraft": aircraft})
        out = self.candidate({**sample(), "aircraft": {"icaoCode": "b789"}})
        self.assertEqual(out[8], "B789")

    def test_verified_flights_and_through_records(self):
        key = ("AAA", "BBB", "X1123", MONDAY)
        self.refs.verified.add(key)
        self.assertEqual(self.candidate(sample())[-2], "matched")
        self.refs.through.add(key)
        with self.assertRaisesRegex(adapter.Skip, "not_a_nonstop_leg"):
            self.candidate(sample())


class OperatorAuditTests(unittest.TestCase):
    """Dual-designator and route checks with synthetic December reports."""

    def check_identity(self, iata, icao, name, number, origin, dest, country, other, raw=None):
        refs = references()
        refs.airports = {origin: {"country": country}, dest: {"country": other}}
        airline = {"iataCode": iata, "icaoCode": icao, "name": name}
        flight = {
            "number": number,
            "iataNumber": iata + number if iata else "",
            "icaoNumber": raw or icao + number,
        }
        return adapter.reviewed_identity(airline, flight, refs, (origin, dest), MONDAY)

    def test_domestic_japan_with_reused_peripheral_code(self):
        identity = "JL", "JTL", "JET LINX AVIATION", "2201"
        self.assertEqual(self.check_identity(*identity, "ITM", "SDJ", "JP", "JP"), ("JL", "JL2201"))
        self.assertIsNone(self.check_identity(*identity, "LAS", "LAX", "US", "US"))
        self.assertIsNone(self.check_identity(*identity, "ITM", "SDJ", "JP", "JP", raw="JTL1234"))
        self.assertIsNone(
            self.check_identity("JL", "JTL", "JET LINX AVIATION", "6747", "NRT", "ORD", "JP", "US")
        )

    def test_canadian_and_us_operator_designators(self):
        self.assertEqual(
            self.check_identity("P3", "PTR", "PORTER", "2411", "YTZ", "YOW", "CA", "CA"),
            ("PD", "PD2411"),
        )
        self.assertEqual(
            self.check_identity("HA", "HAL", "HAWAIIAN AIRLINES", "1001", "ITO", "HNL", "US", "US"),
            ("AS", "AS1001"),
        )
        self.assertIsNone(
            self.check_identity("HA", "HAL", "HAWAIIAN AIRLINES", "1001", "JFK", "LAX", "US", "US")
        )
        self.assertEqual(
            self.check_identity("3H", "AIE", "AIR INUIT", "802", "YPX", "AKV", "CA", "CA"),
            ("3H", "3H802"),
        )
        self.assertIsNone(
            self.check_identity("3H", "AIE", "AIR INUIT", "2850", "YPX", "AKV", "CA", "CA")
        )

    def test_pacific_islands_and_western_australia(self):
        self.assertEqual(
            self.check_identity("VT", "VTA", "AIR TAHITI", "421", "PPT", "BOB", "PF", "PF"),
            ("VT", "VT421"),
        )
        self.assertIsNone(
            self.check_identity("VT", "VTA", "AIR TAHITI", "421", "PPT", "LAX", "PF", "US")
        )
        self.assertEqual(
            self.check_identity("", "QLK", "QANTASLINK", "2320", "BNE", "BDB", "AU", "AU"),
            ("QLK", "QF2320"),
        )
        self.assertIsNone(
            self.check_identity("", "QLK", "QANTASLINK", "6077", "HNL", "NAN", "US", "FJ")
        )
        self.assertEqual(
            self.check_identity("Q6", "SKP", "SKYTRANS", "54", "CNS", "ABM", "AU", "AU"),
            ("SKP", "Q654"),
        )

    def test_mainland_subsidiaries_and_freight_exclusion(self):
        self.assertEqual(
            self.check_identity("", "CCD", "DALIAN AIRLINES", "8901", "DLC", "PEK", "CN", "CN"),
            ("CCD", "CA8901"),
        )
        self.assertEqual(
            self.check_identity("", "BJN", "BEIJING AIRLINES", "8383", "PKX", "HRB", "CN", "CN"),
            ("BJN", "CA8383"),
        )
        self.assertIsNone(
            self.check_identity("", "BJN", "BEIJING AIRLINES", "8384", "PKX", "HRB", "CN", "CN")
        )
        self.assertEqual(
            self.check_identity("Y8", "YZR", "SUPARNA AIRLINES", "7945", "HAK", "CGO", "CN", "CN"),
            ("Y8", "Y87945"),
        )
        self.assertIsNone(
            self.check_identity("Y8", "YZR", "SUPARNA AIRLINES", "7471", "PVG", "AMS", "CN", "NL")
        )

    def test_regional_identities_require_name_and_market(self):
        self.assertEqual(
            self.check_identity("8B", "TNU", "TRANSNUSA", "19", "MEL", "DPS", "AU", "ID"),
            ("TNU", "8B19"),
        )
        self.assertEqual(
            self.check_identity("AW", "AFW", "AFRICA WORLD AIRLINES", "111", "KMS", "ACC", "GH", "GH"),
            ("AW", "AW111"),
        )
        self.assertIsNone(
            self.check_identity("AW", "AFW", "OTHER AIRLINE", "111", "KMS", "ACC", "GH", "GH")
        )
        self.assertIsNone(
            self.check_identity("AW", "AFW", "AFRICA WORLD AIRLINES", "111", "JFK", "LAX", "US", "US")
        )
        self.assertEqual(
            self.check_identity("Z2", "EZD", "PHILIPPINES AIRASIA", "325", "MNL", "MPH", "PH", "PH"),
            ("Z2", "Z2325"),
        )


class GapReviewTests(unittest.TestCase):
    def setUp(self):
        self.week = date(2026, 12, 7)
        self.refs = references()

    def report(self, pair, iata, icao, name, number):
        row = sample()
        a, b = pair[:3], pair[3:]
        for k in (a, b):
            self.refs.airports[k] = {"country": "US", "icao": "", "tz": "UTC"}
        self.refs.markets.add((a, b))
        row["departure"] = {"iataCode": a, "scheduledTime": "2026-12-07T08:30:00"}
        row["arrival"] = {"iataCode": b, "scheduledTime": "2026-12-07T09:10:00"}
        row["airline"] = {"iataCode": iata, "icaoCode": icao, "name": name}
        row["flight"] = {
            "number": number,
            "iataNumber": iata + number if iata else "",
            "icaoNumber": icao + number if icao else "",
        }
        return row

    def run_case(self, row, start=None):
        monday = start or self.week
        return adapter.candidate(row, self.refs, monday, monday + timedelta(days=6), "local")

    def test_conflicting_iata_and_old_operating_designators(self):
        for pair, iata, icao, name, number, expected in (
            ("FAIFYU", "8V", "ACP", "Astral Aviation", "335", ("8V335", "WRF")),
            ("FAIFYU", "8V", "WRF", "Wright Air Service", "335", ("8V335", "WRF")),
            ("YQTYAM", "YP", "PAG", "Perimeter Aviation", "370", ("JV370", "PAG")),
            ("ANCDUT", "VC", "VAL", "Voyageur Airways", "1101", ("VC1101", "VC")),
            ("KNSBWT", "SH", "CGS", "Solitair", "875", ("SH875", "SH")),
            ("GOXNDC", "OG", "SDG", "Star Air", "252", ("S5252", "S5")),
            ("SDQGUA", "DW", "DWI", "Flycana", "4600", ("DM4600", "DM")),
            ("SPUDBV", "C3", "TDR", "Trade Air", "821", ("C3821", "C3")),
            ("OSIZAG", "C3", "TDR", "Trade Air", "811", ("C3811", "C3")),
        ):
            with self.subTest(pair=pair, code=icao):
                row = self.report(pair, iata, icao, name, number)
                self.assertEqual(self.run_case(row)[3:5], expected)

    def test_no_backfill_for_prior_operating_weeks(self):
        row = self.report("FAIFYU", "8V", "ACP", "Astral Aviation", "335")
        for day in ("2026-09-21", "2026-12-14"):
            row["departure"]["scheduledTime"] = f"{day}T08:30"
            row["arrival"]["scheduledTime"] = f"{day}T09:10"
            with self.subTest(day=day), self.assertRaises(adapter.Skip):
                self.run_case(row, date.fromisoformat(day))

    def test_cross_market_charters_and_freighters_stay_out(self):
        for fields in (
            ("NBOMGQ", "8V", "ACP", "Astral Aviation", "335"),
            ("FAIFYU", "8V", "ACP", "Astral Aviation", "52"),
            ("BGYRMF", "C3", "TDR", "Trade Air", "3140"),
            ("YQTYAM", "YP", "PAG", "Other airline", "370"),
            ("ANCANI", "7S", "RYA", "Ryan Air", "219"),
            ("YXEYPA", "8T", "TIN", "Air Tindi", "702"),
        ):
            with self.subTest(fields=fields), self.assertRaises(adapter.Skip):
                self.run_case(self.report(*fields))
        row = self.report("FAIFYU", "8V", "WRF", "Wright Air Service", "335")
        row["isCargo"] = True
        with self.assertRaisesRegex(adapter.Skip, "excluded_service"):
            self.run_case(row)

    def test_blank_carrier_requires_exact_official_sector_number_clocks_and_day(self):
        row = self.report("JNUAGN", "", "", "EMPTY", "101")
        self.assertEqual(self.run_case(row)[3:5], ("J5101", "J5"))
        for change in ("clock", "weekday", "year", "identity", "number", "market", "mode"):
            row = self.report("JNUAGN", "", "", "EMPTY", "101")
            mode = "local"
            if change == "clock":
                row["arrival"]["scheduledTime"] = "2026-12-07T09:11"
            elif change == "weekday":
                row["departure"]["scheduledTime"] = "2026-12-13T08:30"
                row["arrival"]["scheduledTime"] = "2026-12-13T09:10"
            elif change == "year":
                row["arrival"]["scheduledTime"] = "2027-12-07T09:10"
            elif change == "identity":
                row["airline"]["name"] = "Private Owner"
            elif change == "number":
                row["flight"]["number"] = "1101"
            elif change == "market":
                row = self.report("AGNJNU", "", "", "EMPTY", "101")
            else:
                mode = "utc"
            with (
                self.subTest(change=change),
                patch.object(adapter, "ZoneInfo", return_value=UTC),
                self.assertRaises(adapter.Skip),
            ):
                adapter.candidate(row, self.refs, self.week, self.week + timedelta(days=6), mode)


class AirportAliasTests(unittest.TestCase):
    """Synthetic departures and arrivals with reviewed public station metadata."""

    def setUp(self):
        self.refs = references()
        self.refs.airports.update(
            {
                "JGS": {
                    "icao": "ZSGS",
                    "country": "CN",
                    "lat": 26.8569,
                    "lon": 114.737,
                    "tz": "Asia/Shanghai",
                },
                "TVS": {
                    "icao": "ZBSN",
                    "country": "CN",
                    "lat": 39.7178,
                    "lon": 118.0026,
                    "tz": "Asia/Shanghai",
                },
                "LUM": {
                    "icao": "ZPMS",
                    "country": "CN",
                    "lat": 24.4011,
                    "lon": 98.5317,
                    "tz": "Asia/Shanghai",
                },
                "LCX": {
                    "icao": "ZSLO",
                    "country": "CN",
                    "lat": 25.6759,
                    "lon": 116.7459,
                    "tz": "Asia/Shanghai",
                },
            }
        )
        self.refs.airport_aliases = adapter.reviewed_airport_aliases(self.refs.airports)
        self.refs.markets.update({("JGS", "TVS"), ("LCX", "LUM")})

    def test_reference_matrix_rejects_crossed_iata_and_station_codes(self):
        data = adapter._STATION_IDENTIFIERS
        stations = {
            iata: {"country": country, "icao": current, "lat": lat, "lon": lon}
            for iata, (country, current, _, lat, lon) in data.items()
        }
        valid = adapter.reviewed_airport_aliases(stations)
        self.assertEqual(len(valid), 27)
        for key, (_, code, alternate, _, _) in data.items():
            self.assertNotEqual(code, alternate)
            self.assertEqual({i for i, alias in valid if alias == alternate}, {key})
        for refused in (("TVS", "ZLDH"), ("NYK", "HKNY"), ("KYS", "GAKY"), ("NAM", "WAPR")):
            self.assertNotIn(refused, valid)

    def test_same_site_at_both_ends_counted_once_per_input(self):
        audit = Counter()
        for origin, dep_code, dest, arr_code in (
            ("JGS", "zsja", "TVS", "zbts"),
            ("LCX", "zsld", "LUM", "zplx"),
        ):
            row = sample()
            row["departure"].update(iataCode=origin, icaoCode=dep_code)
            row["arrival"].update(iataCode=dest, icaoCode=arr_code)
            record = adapter.candidate(row, self.refs, MONDAY, END, "local", audit=audit)
            self.assertEqual(record[1:3], (origin, dest))
        self.assertEqual(audit["airport_alias_rows"], 2)
        self.assertEqual(self.refs.airports["TVS"]["icao"], "ZBSN")

    def test_wrong_airport_and_reassigned_identifier_still_rejected(self):
        row = sample()
        row["departure"].update(iataCode="JGS", icaoCode="ZSGS")
        row["arrival"].update(iataCode="TVS")
        for code in ("ZLDH", "ZSJA", "ZZZZ"):
            row["arrival"]["icaoCode"] = code
            with self.subTest(code=code), self.assertRaisesRegex(adapter.Skip, "airport_code_mismatch"):
                adapter.candidate(row, self.refs, MONDAY, END, "local")

    def test_alias_fails_closed_after_catalog_drift(self):
        for change in ({"lat": 40}, {"lon": 117}, {"country": "US"}, {"icao": "ZNEW"}):
            catalog = {**self.refs.airports, "TVS": {**self.refs.airports["TVS"], **change}}
            self.assertNotIn(("TVS", "ZBTS"), adapter.reviewed_airport_aliases(catalog))
        other = {**self.refs.airports, "DDD": {"icao": "ZBTS"}}
        self.assertNotIn(("TVS", "ZBTS"), adapter.reviewed_airport_aliases(other))

    def test_unreviewed_period_and_unknown_market_unchanged(self):
        row = sample()
        row["departure"].update(iataCode="JGS", icaoCode="ZSJA")
        row["arrival"].update(iataCode="LUM", icaoCode="ZPLX")
        with self.assertRaisesRegex(adapter.Skip, "unconfirmed_passenger_market"):
            adapter.candidate(row, self.refs, MONDAY, END, "local")
        row["arrival"].update(iataCode="TVS", icaoCode="ZBTS")
        row["departure"]["scheduledTime"] = "2027-01-01T08:00"
        with self.assertRaisesRegex(adapter.Skip, "airport_code_mismatch"):
            adapter.candidate(row, self.refs, date(2027, 1, 1), date(2027, 1, 2), "local")


class FileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.output = self.folder / "candidate.jsonl"
        self.root = Path(adapter.__file__).resolve().parents[2]
        self.enterContext(patch.object(adapter, "ROOT", self.folder / "web"))
        self.enterContext(patch.object(adapter, "references", side_effect=references))

    def add(self, name, data):
        path = self.folder / name
        raw = json.dumps(data).encode("utf-8")
        path.write_bytes(gzip.compress(raw) if name.endswith(".gz") else raw)
        return path

    def run_adapter(self, *paths):
        return adapter.normalize(list(paths), self.output, MONDAY, END)

    def test_compressed_files_status_precedence_and_weekly_validator(self):
        self.add("a.json", [sample(status="active"), sample(status="cancelled")])
        row = {**sample(), "codeshared": None, "aircraft": {"icaoCode": "B789"}}
        b = self.add("b.json.gz", [row, {**sample(), "codeshared": {"flight": {}}}])
        report = self.run_adapter(self.folder / "*.json*", b)
        self.assertEqual(report["files"], 2)
        self.assertEqual(report["input_rows"], 4)
        self.assertEqual(report["retained"], 1)
        self.assertEqual(report["landed"], 1)
        self.assertEqual(report["departed"], 0)
        self.assertEqual(report["duplicates"], 1)
        self.assertEqual(report["marketing"], 1)
        self.assertEqual(report["cancelled"], 1)
        self.assertEqual(report["coverage"], "partial")
        item = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(item["type"], "B789")
        self.assertNotIn("actualTime", item)
        self.assertNotIn("estimatedTime", item)
        result = subprocess.run(
            [
                sys.executable,
                str(self.root / "scripts/ingest/ingest.py"),
                str(self.output),
                "--week",
                str(MONDAY),
                "--check",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        stats = json.loads(result.stdout)
        self.assertEqual(stats["departures"], 1)
        self.assertEqual(stats["complete_routes"], 0)

    def test_conflicting_schedules_quarantined(self):
        other = sample()
        other["departure"]["scheduledTime"] = "2026-12-14T08:00:00"
        p = self.add("x.json", [sample(), other, sample(num="456")])
        report = self.run_adapter(p)
        self.assertEqual(report["conflicting_keys"], 1)
        self.assertEqual(report["conflicting_rows"], 2)
        self.assertEqual(report["retained"], 1)
        self.assertEqual(json.loads(self.output.read_bytes())["number"], "X1456")

    def test_unmarked_copy_cannot_override_freight_flag(self):
        p = self.add("x.json", [sample(), {**sample(), "isCargo": True}, sample(num="456")])
        report = self.run_adapter(p)
        self.assertEqual(report["excluded_service"], 1)
        self.assertEqual(report["retained"], 1)
        self.assertEqual(report["conflicting_keys"], 1)

    def test_strongest_movement_wins_without_merging_clocks(self):
        plan = sample(status="scheduled")
        plan["departure"]["scheduledTime"] = "2026-12-14T01:00:00"
        del plan["departure"]["actualTime"], plan["departure"]["actualRunway"]
        departed = sample(status="active")
        departed["departure"]["scheduledTime"] = "2026-12-14T03:01:00"
        landed = sample()
        for records in ([plan, departed, landed], [landed, plan, departed], [plan, departed]):
            p = self.add("history.json", records)
            report = adapter.normalize([p], self.output, MONDAY, END, "local", True, True)
            item = json.loads(self.output.read_bytes())
            self.assertEqual(item["evidence"], "landed" if landed in records else "departed")
            self.assertEqual(item["departs"], "06:01" if landed in records else "03:01")
            self.assertEqual(report["superseded"], len(records) - 1)
            self.assertEqual(report["planned_only"], 0)
            self.assertEqual(report["conflicting_rows"], 0)

    def test_cancelled_counterpart_suppresses_plan(self):
        plan = sample(status="scheduled")
        del plan["departure"]["actualTime"], plan["departure"]["actualRunway"]
        p = self.add(
            "history.json", [plan, sample(status="cancelled"), sample(num="456", status="scheduled")]
        )
        report = adapter.normalize([p], self.output, MONDAY, END, "local", True, True)
        self.assertEqual(report["retained"], 1)
        self.assertEqual(report["cancelled_plans"], 1)
        self.assertEqual(report["planned_only"], 1)
        self.assertEqual(report["landed"] + report["departed"], 0)
        self.assertEqual(json.loads(self.output.read_bytes())["number"], "X1456")

    def test_nested_globs_and_staging_paths(self):
        (self.folder / "raw" / "subfolder").mkdir(parents=True)
        self.add("raw/a.json.gz", [sample(status="active")])
        self.add("raw/subfolder/b.json.gz", [sample(num="456")])
        self.output = self.folder / "web/data/aviation-edge/period/example.jsonl"
        report = self.run_adapter(self.folder / "raw" / "**" / "*.json.gz")
        self.assertTrue(self.output.is_file())
        self.assertEqual(report["retained"], 2)
        self.assertEqual(report["files"], 2)
        for folder in ("public", "dist", "data/verified", "data/aviation-edge-other"):
            self.output = self.folder / "web" / folder / "unwanted.jsonl"
            with self.assertRaises(ValueError):
                self.run_adapter(self.folder / "raw" / "**" / "*.json.gz")

    def test_extended_cli_and_count_balance(self):
        source = self.add(
            "input.json.gz",
            [
                sample(status="scheduled"),
                sample(num="124", status="active"),
                sample(num="125"),
                {**sample(num="126"), "status": "active", "isCanceled": "1"},
                {**sample(num="127"), "status": "active", "isCargo": "false", "bookable": "true"},
            ],
        )
        summary = io.StringIO()
        with redirect_stdout(summary):
            adapter.main(
                [
                    str(source),
                    "--start",
                    str(MONDAY),
                    "--end",
                    str(END),
                    "--time-mode",
                    "local",
                    "--include-scheduled",
                    "--emit-evidence",
                    "--output",
                    str(self.output),
                ]
            )
        counts = json.loads(summary.getvalue())
        lines = [json.loads(line) for line in self.output.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["evidence"] for r in lines], ["plan", "departed", "landed", "departed"])
        self.assertEqual(
            counts["retained"], counts["planned_only"] + counts["departed"] + counts["landed"]
        )
        self.assertEqual(counts["retained"], counts["matched"] + counts["service"] + counts["inferred"])
        self.assertEqual(counts["cancelled"], 1)

    def test_error_or_empty_result_does_not_overwrite(self):
        self.output.write_text("previous", encoding="utf-8")
        for data in ([], {"error": "PRIVATE_VALUE"}, [sample(status="active-missing")]):
            path = self.add("response.json", data)
            with self.assertRaises(ValueError) as raised:
                self.run_adapter(path)
            self.assertNotIn("PRIVATE_VALUE", str(raised.exception))
            self.assertEqual(self.output.read_text(encoding="utf-8"), "previous")

    def test_paths_and_date_mode(self):
        with self.assertRaises(ValueError):
            self.run_adapter(self.folder / "credential.env")
        with self.assertRaises(ValueError):
            self.run_adapter(self.add("api-key.json", []))
        source = self.add("plain.json", [sample()])
        with self.assertRaises(ValueError):
            adapter.normalize([source], self.folder / "web" / "public" / "leak.jsonl", MONDAY, END)
        with self.assertRaises(ValueError):
            adapter.normalize([source], self.output, END, MONDAY)
        with self.assertRaises(ValueError):
            adapter.normalize([source], self.output, MONDAY, END, "guess")


if __name__ == "__main__":
    unittest.main()
