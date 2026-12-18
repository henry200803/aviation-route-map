"""Filter local Aviation Edge flightsHistory JSON arrays into private AirAtlas JSONL."""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[2]
# The network provider omits some independently confirmed passenger markets.
# Match exact public flight numbers instead of opening a whole country pair,
# including operators with both charter and scheduled products.
SUPPLEMENTAL_SERVICES = {
    ("PVG", "IKA"): {"W576"},
    ("IKA", "PVG"): {"W577"},
    ("PEK", "IKA"): {"W578"},
    ("IKA", "PEK"): {"W579"},
    ("CAN", "IKA"): {"W580", "W590"},
    ("IKA", "CAN"): {"W581", "W591"},
}
SOURCE = "https://aviation-edge.com/historical-flight-schedules-api/"
STRENGTH = {"plan": 0, "departed": 1, "landed": 2}
DAY = timedelta(days=1)
ISO_TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ](?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9](?:\.[0-9]+)?)?(?:Z|[+-][0-9]{2}:?[0-9]{2})?"
)
SUFFIX = re.compile(r"([0-9]{1,4})([A-Z]?)")
SECRET_FILE = re.compile(
    r"(?:^|[._-])(?:\.?env|.*key|tokens?|secrets?|credentials?|password|auth)(?:$|[._-])", re.IGNORECASE
)

# Broad exclusions for mixed fleets. These deliberately sacrifice coverage.
# See scripts/observations/candidates.sql and the adapter's source notes.
MIXED_NUMBER = re.compile(
    r"(?:SY[38]\d{3}|VA9\d{3}|KE99\d{2}|JL67\d{2}|NH8\d{3}|3U9[346]\d{2}|"
    r"QF7\d{3}|MS5\d{3}|TK6\d{3}|SV9\d{2}|CX20\d{2}|G396\d{2}|KQ23\d{2}|"
    r"EK9\d{3}|QR8\d{3}|SQ7\d{3}|CI5\d{3}|BR6\d{3}|LH8\d{3})[A-Z]?"
)
# Dated review of mixed passenger/freighter numbers. Do not extend this
# rule to another season or a new assignment of the airline code.
REVIEWED_CARGO_RISK = re.compile(
    r"(?:KE[235]\d\d|AS70\d\d|AF67[234]\d|AC72(?:[4-6]\d|7[01])|"
    r"IJ(?:407|408|410|411|438|439|444|445|451|452))[A-Z]?"
)
EXCLUDED_NAME = re.compile(
    r"CARGO|KARGO|FREIGHT|LOGISTICS|货运|貨運|貨物|货物|包机|包機|CHARTER|POSTAL"
)
CARGO = re.compile(
    EXCLUDED_NAME.pattern + "|"
    r"BCF|PCF|BDSF|DBSF|P2F|SCD|MRTT|\b(?:QC|BBJ|ACJ|VIP)\b|"
    r"(?<![A-Z0-9])[AB]?[0-9A-Z-]{2,}F(?:\W|$)|\([FP]\)|77X|77Y|74N|76Y|73Y|32P"
)
PASSENGER_TYPES = frozenset(
    """A19N A20N A21N A318 A319 A320 A321 A332 A333 A338 A339 A342 A343 A345 A346
    A359 A35K A388 AJ27 BCS1 BCS3 C919 B712 B732 B733 B734 B735 B736 B737 B738 B739
    B37M B38M B39M B744 B748 B752 B753 B762 B763 B764 B772 B773 B77L B77W B788 B789
    B78X CRJ1 CRJ2 CRJ7 CRJ9 CRJX E135 E145 E45X E170 E75L E75S E190 E195 E290 E295
    F70 F100 RJ85 RJ1H SU95 AT43 AT45 AT46 AT72 AT73 AT75 AT76 DH8A DH8B DH8C DH8D
    SF34 SB20 F50 B190 C402 C208 DHC6 D328 D228 JS32 JS41 MD82 MD83 MD88 MD90 T204 MA60""".split()  # noqa: SIM905
)
AMBIGUOUS_TYPES = {"B744", "B748", "B752", "B762", "B763", "B77L"}
MIXED_EQUIPMENT = {
    ("AC", "B763"),
    ("AS", "A333"),
    ("T5", "A332"),
    ("6E", "A321"),
    ("AD", "A321"),
    ("QF", "A321"),
    ("IJ", "A321"),
}


# Exact station identities reviewed for the December 2026 release. In order:
# country, local catalog ICAO, accepted provider identifier, reference lat/lon.
# Some providers fill "icaoCode" from a GPS/local identifier, e.g. DIU/VA1P.
# This is a read-only compatibility list, never a change to the map catalog.
# Evidence and rejected reassignments: docs/aviation-edge-normalize.md.
# fmt: off
_STATION_IDENTIFIERS = {
    "BUW": ("ID", "WAWB", "WAAB", -5.4860, 122.5698),
    "CCM": ("BR", "SSIM", "SBCM", -28.7257, -49.4245),
    "DIU": ("IN", "VADU", "VA1P", 20.7142, 70.9219),
    "FRW": ("BW", "FBPM", "FBFT", -21.1592, 27.4688),
    "GGR": ("SO", "HCGR", "HCMW", 8.4585, 48.5681),
    "HJR": ("IN", "VEKO", "VAKJ", 24.8172, 79.9186),
    "IKG": ("KG", "UCFK", "UCFP", 42.5081, 78.4078),
    "ILP": ("NC", "NWWE", "NWEE", -22.5889, 167.4560),
    "JGS": ("CN", "ZSGS", "ZSJA", 26.8569, 114.7370),
    "KWB": ("ID", "WAHU", "WARU", -5.8009, 110.4784),
    "LAH": ("ID", "WAEL", "WAPH", -0.6338, 127.5054),
    "LCX": ("CN", "ZSLO", "ZSLD", 25.6759, 116.7459),
    "LNU": ("ID", "WAQM", "WALM", 3.5753, 116.6198),
    "LSW": ("ID", "WIMA", "WITM", 5.2267, 96.9503),
    "LUM": ("CN", "ZPMS", "ZPLX", 24.4011, 98.5317),
    "NDC": ("IN", "VAND", "VOND", 19.1833, 77.3167),
    "NTX": ("ID", "WIDO", "WION", 3.9087, 108.3880),
    "OLZ": ("RU", "UEMO", "UEMK", 60.4018, 120.4761),
    "PLW": ("ID", "WAFF", "WAML", -0.9165, 119.9086),
    "SHC": ("ET", "HASR", "HASC", 14.0757, 38.2736),
    "SMQ": ("ID", "WAGS", "WAOS", -2.4992, 112.9750),
    "TJQ": ("ID", "WIKT", "WIKD", -2.7441, 107.7545),
    "TLQ": ("CN", "ZWTL", "ZWTP", 43.0308, 89.0987),
    "TTE": ("ID", "WAEE", "WAMT", 0.8310, 127.3816),
    "TVS": ("CN", "ZBSN", "ZBTS", 39.7178, 118.0026),
    "WUU": ("SS", "HSWW", "HJWW", 7.7258, 27.9750),
    "YRA": ("CA", "CYRA", "CEV4", 64.1161, -117.3100),
}
# fmt: on


def reviewed_airport_aliases(airports: dict) -> frozenset[tuple[str, str]]:
    """Fail closed on a relocated airport, catalog change, or code reassignment."""
    catalog_codes = {a.get("icao") for a in airports.values()}
    accepted = set()
    for iata, (country, current, alternate, lat, lon) in _STATION_IDENTIFIERS.items():
        station = airports.get(iata)
        if (
            not station
            or alternate in catalog_codes
            or station.get("icao") != current
            or station.get("country") != country
        ):
            continue
        north, east = station.get("lat"), station.get("lon")
        if not isinstance(north, (int, float)) or not isinstance(east, (int, float)):
            continue
        # The 2 km proximity check protects against drift in the local catalog.
        # It is never used to discover or guess an alias.
        if math.hypot(north - lat, (east - lon) * math.cos(math.radians(lat))) * 111.32 <= 2:
            accepted.add((iata, alternate))
    return frozenset(accepted)


@dataclass
class References:
    airports: dict
    operators: dict
    markets: set
    nonstop: set
    verified: set
    through: set
    network_date: str
    airport_aliases: frozenset[tuple[str, str]] = frozenset()


def references() -> References:
    """Only bundled public tables are consulted. No historical observations are joined."""
    airports = {a["iata"]: a for a in json.loads((ROOT / "public/data/airports.json").read_bytes())}
    passenger = set()
    for branch in ("observations/operators.csv", "aviation_edge/passenger_operators.csv"):
        with (ROOT / "scripts" / branch).open(encoding="utf-8-sig") as file:
            passenger.update(r["icao"] for r in csv.DictReader(file) if r["icao"])
    operators = defaultdict(set)
    for carrier in json.loads((ROOT / "public/data/carriers.json").read_bytes()):
        if carrier["iata"] and carrier["icao"] in passenger:
            operators[carrier["iata"]].add(carrier["icao"])
    network = json.loads((ROOT / "data/network/network.json").read_bytes())
    markets = {(k, to) for k, a in network["airports"].items() for to in a["destinations"]}
    nonstop, verified, through = set(), set(), set()
    for path in (ROOT / "data/verified").glob("*/schedules.json"):
        timetable = json.loads(path.read_bytes())
        monday = date.fromisoformat(timetable["week"])
        for route in timetable["routes"]:
            pair = route["from"], route["to"]
            for flight in route["flights"]:
                is_stop = bool(flight.get("via"))
                if not is_stop:
                    nonstop.add(pair)
                for weekday in flight["days"]:
                    local = monday + (int(weekday) - 1) * DAY
                    key = (*pair, flight["number"], local)
                    (through if is_stop else verified).add(key)
    return References(
        airports,
        dict(operators),
        markets,
        nonstop,
        verified,
        through,
        network["date"],
        reviewed_airport_aliases(airports),
    )


class Skip(Exception):
    """A countable rejection. The reason contains no fields from the private input."""


def text(value) -> str:
    return value.strip().upper() if isinstance(value, str) else ""


def scheduled(value, tz: str, time_mode: str) -> datetime:
    value = text(value)
    if not ISO_TIME.fullmatch(value):
        raise Skip("missing_or_invalid_schedule")
    try:
        stamp = datetime.fromisoformat(value)
        if time_mode == "local":
            # The provider documents airport-local wall times. A suffix must
            # not silently move the date or hour into the machine's zone.
            return stamp.replace(tzinfo=None)
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=UTC)
        return stamp.astimezone(ZoneInfo(tz)).replace(tzinfo=None)
    except ZoneInfoNotFoundError:
        raise ValueError(
            "UTC conversion requires an IANA time zone database for every airport"
        ) from None
    except (ValueError, OverflowError):
        raise Skip("missing_or_invalid_schedule") from None


def service_number(value) -> str:
    raw = str(value) if type(value) is int else text(value)
    match = SUFFIX.fullmatch(raw)
    if not match or not int(match[1]):
        raise Skip("invalid_number")
    return str(int(match[1])) + match[2]


# December 2026 feed aliases, anchored to an exact pair and number. Use the
# locally reviewed commercial designator, never an ICAO callsign as a ticket
# number. Checks include data/verified/{au-*,sh-*}, scripts/carriers/catalog.csv
# and independent, recurring carrier/sector observations. The same numeric
# suffix on another airline or another airport pair proves nothing.
_REVIEWED_NUMBERS = {
    ("AK", "AXM", "KUL-PVG"): ("D7", {"331"}),
    ("AK", "AXM", "KUL-MEL"): ("D7", {"219"}),
    ("AK", "AXM", "DMK-NRT"): ("XJ", {"601", "603", "607"}),
    ("AK", "AXM", "CNX-TPE"): ("FD", {"243"}),
    ("AK", "AXM", "CTS-TPE"): ("FD", {"242"}),
    ("AK", "AXM", "DMK-TPE"): ("FD", {"231"}),
    ("VJ", "VJC", "BKK-PVG"): ("VZ", {"3525"}),
    ("VJ", "VJC", "BKK-NRT"): ("VZ", {"831"}),
    ("VJ", "VJC", "BKK-TPE"): ("VZ", {"567", "569", "571"}),
    ("VJ", "VJC", "CTS-TPE"): ("VZ", {"570"}),
    ("ID", "BTK", "KUL-PVG"): ("OD", {"617"}),
    ("ID", "BTK", "KUL-NRT"): ("OD", {"873"}),
    ("ID", "BTK", "KUL-TPE"): ("OD", {"699"}),
    ("ID", "BTK", "KUL-SYD"): ("OD", {"120", "122"}),
    ("ID", "BTK", "DPS-MEL"): ("OD", {"178"}),
    ("ID", "BTK", "DPS-SYD"): ("OD", {"172"}),
    ("FM", "CSH", "MEL-PVG"): ("MU", {"737", "738", "739", "740"}),
    ("HA", "HAL", "HNL-JFK"): ("AS", {"829"}),
    ("HA", "HAL", "HNL-SYD"): ("AS", {"852"}),
    ("WE", "PTA", "ICN-NRT"): ("4V", {"502", "504"}),
    ("SL", "SZS", "NRT-TPE"): ("SL", {"395"}),
    ("SL", "SZS", "DMK-TPE"): ("SL", {"395", "397"}),
    ("Z2", "EZD", "MNL-TPE"): ("Z2", {"125", "127", "129"}),
    # The provider sometimes labels JL as Jet Linx (JTL). Only independently
    # identified Japan Airlines flights qualify. Never rescue the JL67xx block.
    ("JL", "JTL", "KIX-PVG"): ("JL", {"891", "894"}),
    ("JL", "JTL", "NGO-NRT"): ("JL", {"3087"}),
    ("JL", "JTL", "NRT-TPE"): ("JL", {"809"}),
    ("JL", "JTL", "BKK-NRT"): ("JL", {"707"}),
    ("JL", "JTL", "BOS-NRT"): ("JL", {"8"}),
    ("JL", "JTL", "NRT-SAN"): ("JL", {"66"}),
}

# The local operator code disambiguates an IATA code shared with another
# carrier in the catalog. Retain the actual published number incl. prefix.
_LOCAL_OPERATORS = {
    ("Q6", "SKP", "LDH-SYD", "SKYTRANS"): {"11", "12", "13", "14", "15", "16", "17", "18"},
    ("FP", "FRE", "CAZ-SYD", "FLYPELICAN"): {"823", "825", "827", "889"},
    ("FP", "FRE", "NTL-SYD", "FLYPELICAN"): {"214"},
    ("8B", "TNU", "DPS-MEL", "TRANSNUSA"): {"19"},
}

# Only domestic sectors of these operators are quarantined. Airport country
# alone must not suppress locally operating affiliates or fifth freedom flights.
_NO_LOCAL_SALE = {
    "US": {("CX", "CPA"), ("KE", "KAL"), ("BR", "EVA"), ("CI", "CAL"), ("QR", "QTR")},
    "AU": {("CX", "CPA"), ("QR", "QTR")},
}

# Only use the narrower National Jet Systems attribution for numbers on
# the locally reviewed QantasLink A220 roster (data/verified/au-qf).
_QJE_NUMBERS = {
    ("SYD", "MEL"): {"1505", "1509", "1513", "1515", "1517", "1519"},
    ("MEL", "SYD"): {"1500", "1502", "1504", "1508", "1510", "1514", "1516"},
}


def stations(s: str) -> frozenset[str]:
    return frozenset(s.split())


# A number alone cannot resolve a reassigned IATA code. Require the feed's
# two designators, name and a reviewed market, after checking both flight
# prefixes against the same numeric suffix. See the dated audit in the docs.
_JAL_STATIONS = stations(
    "AKJ AOJ ASJ AXT CTS FUK GAJ HIJ HKD HNA HND ISG ITM IZO KCZ KIJ KIX KKJ KKX KMI KMJ KMQ "
    "KOJ KUH KUM MMB MMY MSJ MYJ NGO NGS OBO OIR OIT OKA OKD OKE OKI OKJ RIS RNJ SDJ SHB SHM "
    "TAK TJH TKN TKS TNE UBJ"
)
_HAC_STATIONS = stations("AXT HKD KUH MMB MSJ OIR OKD RIS SHB")
_HAWAII = stations("HNL OGG LIH KOA ITO")
_PORTER = stations(
    "AUA AUS BNA BOS CUN EWR FLL GCM IAD LAS LAX LGA LIR MBJ MCO MIA NAS ORD PHX PLS PVR RSW SFO "
    "SJD SJO TPA YAM YDF YEG YFC YHM YHU YHZ YLW YOW YQB YQG YQM YQT YTS YTZ YUL YVR YWG YXE YXU YYC YYG YYJ YYT YYZ"
)
_QUEBEC = stations("YBC YBX YGV YHR YHU YIF YNA YPN YQB YUY YVO YWK YZV ZGS ZLT ZTB")
_INUIT = stations("AKV YGL YGW YIK YKG YKL YMT YPH YPX YQB YQC YSK YTQ YUD YUL YVP YWB YZG YZV")
_TAHITI = stations(
    "AHE AUQ AXR BOB FAV GMR HOI HUH KKR MAU MKP MOZ MVT NHV PPT RAR RFP RGI RMT RRR RUR RVV TIH TKX TUB UAH UAP XMH"
)
_DALIAN = stations(
    "BHY CSX CTU DLC HLH HNY HRB HSF JUZ KMG KWL NGB NNG PEK PVG TAO TFU TGO TNA TXN WDS XIY"
)
_SUPARNA = stations(
    "CAN CGO CKG FOC HAK HET HGH HLD HMI HRB HSN KWE LYA MIG NKG NNG PVG SHA SWA SYX SZX TNA TYN ZUH"
)
_BEIJING = {
    "HRB": ("8383", "8384"),
    "MIG": ("8633", "8634"),
    "XIL": ("8625", "8626"),
    "JDZ": ("8661", "8662"),
    "NNG": ("8313", "8314"),
    "HAK": ("8627", "8628"),
    "WDS": ("8603", "8604"),
}
_REGIONAL_STATIONS = {
    ("8B", "TNU", "TRANSNUSA"): (
        stations(
            "BKK BMU CAN CGK DPS HAK HKT JHB KUL LOP MDC MEL PEN PER SIN SKJ SOQ SUB SZB TIM TKG TTE UPG WGP WNI YIA"
        ),
        "ID",
        "TNU",
        "8B",
    ),
    ("Z2", "EZD", "PHILIPPINES AIRASIA"): (
        stations("BCD BKI CEB CGY CRK DAD DMK ILO KHH KLO MFM MNL MPH TAC TPE"),
        "PH",
        "Z2",
        "Z2",
    ),
    ("AW", "AFW", "AFRICA WORLD AIRLINES"): (
        stations("ACC KMS TML TKD ABJ LOS ABV OUA"),
        "GH",
        "AW",
        "AW",
    ),
    ("P4", "APK", "AIR PEACE"): (
        stations("ABB ABJ ABV ACC BNI DLA ENU GMO IBA KAN LGW LHR LOS MIU PHC QOW QRW YOL"),
        "NG",
        "P4",
        "P4",
    ),
}


def passenger_identity(identity, pair, countries, number):
    """Return the resolved carrier and commercial number for a vetted group."""
    one, two = pair
    ports = {one, two}
    domestic = countries[0] if countries[0] == countries[1] else None
    digits = int(number)
    if identity == ("JL", "JTL", "JET LINX AVIATION"):
        if domestic == "JP" and ports <= _JAL_STATIONS and 100 <= digits < 4000:
            return "JL", "JL" + number
    elif identity == ("NTH", "NTH", "HOKKAIDO AIR SYSTEM"):
        if (
            domestic == "JP"
            and ports <= _HAC_STATIONS
            and number[:2] in {"27", "28", "34"}
            and len(number) == 4
        ):
            return "NTH", "JL" + number
    elif identity == ("P3", "PTR", "PORTER"):
        if "CA" in countries and ports <= _PORTER and 100 <= digits < 3000:
            return "PD", "PD" + number
    elif identity == ("HA", "HAL", "HAWAIIAN AIRLINES"):
        if ports & _HAWAII and 800 <= digits < 1300:
            return "AS", "AS" + number
    elif identity == ("Q9", "LIZ", "AIR LIAISON"):
        if domestic == "CA" and ports <= _QUEBEC and 100 <= digits <= 999:
            return "DU", "DU" + number
    elif identity == ("3H", "AIE", "AIR INUIT"):
        if domestic == "CA" and ports <= _INUIT and 500 <= digits < 900:
            return "3H", "3H" + number
    elif identity == ("VT", "VTA", "AIR TAHITI"):
        if (domestic == "PF" and ports <= _TAHITI and 100 <= digits < 1000) or (
            ports == {"PPT", "RAR"} and 34 <= digits <= 37
        ):
            return "VT", "VT" + number
    elif identity == ("", "CCD", "DALIAN AIRLINES"):
        if domestic == "CN" and ports <= _DALIAN and (1100 <= digits < 2000 or 8900 <= digits < 9000):
            return "CCD", "CA" + number
    elif identity == ("", "BJN", "BEIJING AIRLINES"):
        if domestic == "CN" and "PKX" in ports:
            station = two if one == "PKX" else one
            if station in _BEIJING and number == _BEIJING[station][one != "PKX"]:
                return "BJN", "CA" + number
    elif identity == ("Y8", "YZR", "SUPARNA AIRLINES"):
        if domestic == "CN" and ports <= _SUPARNA and (7500 <= digits < 7600 or 7900 <= digits < 8000):
            return "Y8", "Y8" + number
    elif identity == ("Q6", "SKP", "SKYTRANS"):
        if (
            domestic == "AU"
            and ports <= {"ABM", "AUU", "CNS", "EDR", "IRG", "KWM", "MOV", "PPP", "TSV"}
            and digits < 200
        ):
            return "SKP", "Q6" + number
    elif identity == ("FP", "FRE", "FLYPELICAN"):
        if (
            domestic == "AU"
            and ports <= {"CAZ", "CBR", "NAA", "NTL", "OOL", "SYD"}
            and 200 <= digits < 900
        ):
            return "FRE", "FP" + number
    elif identity in _REGIONAL_STATIONS:
        served, home, operator, prefix = _REGIONAL_STATIONS[identity]
        if home in countries and ports <= served and 10 <= digits < 9000:
            return operator, prefix + number
    return None


# Local review of the 7–13 December 2026 operator gaps. Each entry binds
# a reported (IATA, ICAO, name) to (operator, commercial prefix, eligible
# origin + destination + numeric suffix). No transitive or reciprocal matches.
# Scope, source timetable links and rejected identities are in the audit.
# fmt: off
_GAP_IDENTITIES = {
    ("DW", "DWI", "FLYCANA"): ("DM", "DM", stations(
        "AUAPUJ701 CORPUJ6427 CORPUJ6463 CTGSDQ1803 CURSDQ200 EZESDQ3261 GUAPUJ7601 GUASDQ4601 "
        "GUASDQ4603 GUASDQ4605 GYEPUJ6781 KINPUJ801 KINPUJ803 KINPUJ859 KINSDQ301 KINSDQ303 "
        "MDZPUJ6311 MDZPUJ6393 PUJAUA700 PUJCOR6426 PUJCOR6462 PUJCUN7002 PUJCUN7004 PUJCUN7006 "
        "PUJCUN7060 PUJGUA7604 PUJGYE6780 PUJKIN800 PUJKIN802 PUJKIN858 PUJMDZ6310 PUJMDZ6392 "
        "PUJROS6672 PUJROS6676 PUJSFB5220 ROSPUJ6673 ROSPUJ6677 SDQAUA200 SDQCTG1802 SDQEZE3260 "
        "SDQGUA4600 SDQGUA4602 SDQKIN300 SDQKIN302 SDQSJO4400 SDQSJO4460 SDQSXM400 SJOSDQ4401 "
        "SJOSDQ4461"
    )),
    ("8V", "ACP", "ASTRAL AVIATION"): ("WRF", "8V", stations(
        "AETFAI311 AETFAI371 AETFAI381 BTIFAI601 CIKFYU361 FAIFYU335 FAIFYU340 FAIFYU365 FAIHSL440 "
        "FAIKBC360 FAIRBY450 FAIRBY452 FAIRBY470 FAITAL332 FAITAL432 FAITAL440 FAITAL445 FAITAL450 "
        "FAIVEE330 FYUCIK360 FYUFAI264 FYUFAI336 FYUFAI341 FYUFAI361 FYUFAI366 FYUVEE340 HSLFAI441 "
        "NUISCC655 PIZBRW671 RBYFAI451 RBYFAI452 RBYFAI453 RBYFAI471 RBYTAL451 SCCNUI656 TALHSL390 "
        "TALRBY450 VEEFAI331 VEEFAI336 VEEFYU341"
    )),
    ("7S", "RYA", "RYAN AIR"): ("7S", "7S", stations(
        "ANIBET696"
    )),
    ("8V", "WRF", "WRIGHT AIR SERVICE"): ("WRF", "8V", stations(
        "AETFAI311 AETFAI371 AETFAI381 BTIFAI601 CIKFYU361 FAIFYU264 FAIFYU330 FAIFYU335 FAIFYU340 "
        "FAIFYU360 FAIFYU365 FAIHSL440 FAIRBY450 FAIRBY452 FAIRBY470 FAITAL332 FAITAL390 FAITAL432 "
        "FAITAL440 FAITAL445 FAITAL450 FAIVEE330 FYUCIK360 FYUFAI264 FYUFAI331 FYUFAI336 FYUFAI341 "
        "FYUFAI361 FYUFAI366 FYUVEE330 FYUVEE340 HSLFAI441 NUISCC655 PIZBRW671 RBYFAI451 RBYFAI452 "
        "RBYFAI453 RBYFAI471 RBYTAL451 SCCNUI656 TALHSL390 TALRBY450 VEEFAI331 VEEFYU331 VEEFYU341"
    )),
    ("HP", "APF", "AMAPOLA"): ("HP", "HP", stations(
        "AJRARN781 AJRARN787 AJRVHM773 ARNAJR788 ARNHMV762 ARNKRF662 ARNKRF664 ARNKRF724 ARNLYC424 "
        "ARNLYC752 ARNMHQ282 ARNMHQ284 ARNVHM772 GEVARN743 GEVKRF661 GEVKRF663 HMVLYC753 KRFARN661 "
        "KRFARN663 KRFARN725 KRFGEV662 KRFGEV664 LYCARN421 LYCARN423 LYCARN753 LYCHMV752 LYCVHM424 "
        "MHQARN281 MHQARN283 VHMAJR772 VHMARN773 VHMLYC421 VHMLYC423"
    )),
    ("J7", "ABS", "AFRIJET"): ("J7", "J7", stations(
        "FIHLBV375 JNBLBV631 LBVFIH376 LBVPNR356 LBVPNR374 LBVPOG114 LBVPOG116 LBVPOG118 LBVPOG130 "
        "LBVPOG152 LBVPOG180 LBVSSG252 LBVSSG286 PHCLBV281 PHCLBV353 PNRLBV359 PNRLBV365 PNRLBV377 "
        "POGLBV113 POGLBV115 POGLBV117 POGLBV119 POGLBV123 POGLBV131 POGLBV153 POGLBV181 POGLBV183"
    )),
    ("YP", "PAG", "PERIMETER AVIATION"): ("PAG", "JV", stations(
        "YAMYQT371 YAMYQT373 YAMYQT377 YAMYQT807 YPMYXL510 YPMYXL663 YQTYAM370 YQTYAM374 YQTYAM384 "
        "YQTYAM808 YQTYXL317 YQTYXL319 YQTYXL361 YQTYXL591 YRLYWG317 YRLYWG319 YRLYWG361 YRLYXL312 "
        "YRLYXL318 YRLYXL362 YSBYQT385 YSBYYB370 YSBYYB374 YSBYYB382 YSBYYB384 YVZYXL220 YWGYRL312 "
        "YWGYRL318 YWGYRL362 YXLYQT312 YXLYQT318 YXLYQT362 YXLYQT590 YXLYRL317 YXLYRL319 YXLYRL361 "
        "YXLZPB512 YXLZPB522 YXLZRJ522 YYBYSB371 YYBYSB373 YYBYSB377 YYBYSB381 ZPBYXL522 ZRJYXL512"
    )),
    ("8T", "TIN", "AIR TINDI"): ("8T", "8T", stations(
        "YEGYHY245 YEGYPY263 YEGYSM247 YFJYZF213 YFJYZF215 YHYYEG244 YHYYSM246 YPYYEG262 YRAYZF231 "
        "YRAYZF233 YSGYZF201 YSGYZF203 YSGYZF205 YSMYPY262 YZFYFJ212 YZFYFJ214 YZFYRA230 YZFYRA232 "
        "YZFYSG200 YZFYSG202 YZFYSG204 YZFYSM262"
    )),
    ("OG", "SDG", "STAR AIR"): ("S5", "S5", stations(
        "AMDNDC219 AMDPXN618 DIUGOX432 GBIBLR118 GOXDIU431 GOXNDC252 HDONDC186 JRGBBI605 KLHBOM163 "
        "NAGNDC247 NDCAMD218 NDCGOX251 NDCHDO187 NDCNAG248 NDCPNQ249 VDYBLR702"
    )),
    ("VC", "VAL", "VOYAGEUR AIRWAYS"): ("VC", "VC", stations(
        "ANCCDB1210 ANCDUT1101 ANCDUT1103 ANCHOM1401 ANCHOM1403 ANCHOM1602 ANCSDP1201 ANCSDP1210 "
        "ANCSNP1801 ANCUNK1601 CDBANC1103 CDBSDP1210 DUTANC1102 DUTANC1104 HOMANC1402 HOMANC1404 "
        "SDPANC1201 SDPANC1210 SNPANC1802 UNKANC1602"
    )),
    ("C3", "TDR", "TRADE AIR"): ("C3", "C3", stations(
        "DBVSPU822 OSIPUY815 OSIRJK819 OSIZAG811 OSIZAG813 PUYOSI818 PUYSPU815 RJKOSI820 RJKSPU821 "
        "SPUDBV821 SPUPUY818 SPURJK822 ZAGOSI812 ZAGOSI814"
    )),
    ("D3", "DAO", "DAALLO AIRLINES"): ("D3", "D3", stations(
        "BSADXB186 BSAMGQ187 DXBBSA187 GGRMGQ185 HGAJED164 HGAJED168 HGAJED170 JEDHGA165 JEDHGA169 "
        "JEDMGQ167 JEDMGQ171 MGQBSA170 MGQBSA186 MGQGGR184 MGQHGA164 MGQHGA168 MGQHGA188 MGQHGA200 "
        "MGQJED166 MGQNBO300 NBOMGQ301"
    )),
    ("TJ", "GPD", "TRADEWIND AVIATION"): ("TJ", "TJ", stations(
        "ANUSBH702 ANUSBH704 AXASJU601 SBHANU701 SBHANU703 SBHSJU101 SBHSJU103 SBHSJU105 SBHSJU107 "
        "SBHSJU111 SBHSJU113 SBHSJU115 SBHSJU117 SBHSJU121 SBHSJU122 SBHSJU123 SBHSJU125 SBHSJU151 "
        "SBHSJU153 SBHSJU154 SBHSJU155 SBHSJU161 SBHSJU163 SBHSJU165 SBHSJU171 SBHSJU173 SBHSJU175 "
        "SBHSJU203 SBHSJU205 SBHSJU207 SBHSJU213 SBHSJU215 SBHSJU217 SBHSJU223 SBHSJU225 SBHSJU227 "
        "SJUAXA606 SJUSBH100 SJUSBH102 SJUSBH104 SJUSBH106 SJUSBH112 SJUSBH114 SJUSBH116 SJUSBH122 "
        "SJUSBH124 SJUSBH126 SJUSBH150 SJUSBH152 SJUSBH154 SJUSBH160 SJUSBH162 SJUSBH164 SJUSBH170 "
        "SJUSBH172 SJUSBH174 SJUSBH202 SJUSBH204 SJUSBH206 SJUSBH212 SJUSBH214 SJUSBH216 SJUSBH222 "
        "SJUSBH224 SJUSBH226"
    )),
    ("DFL", "DCT", "DIRECTFLIGHT LIMITED"): ("DCT", "DFL", stations(
        "FIELWK2 FIELWK6 FIELWK12 LWKFIE1 LWKFIE5 LWKFIE11 LWKFOA21 LWKFOA25"
    )),
    ("AN", "WSN", "ADVANCED AIR"): ("AN", "AN", stations(
        "ABQSVC102 ABQSVC104 ABQSVC108 ABQSVC114 ABQSVC116 ABQSVC122 ABQSVC126 ABQSVC128 ABQSVC130 "
        "OAKCEC3002 OAKCEC3008 PHXSVC111 PHXSVC113 PHXSVC117 SVCABQ101 SVCABQ103 SVCABQ105 SVCABQ107 "
        "SVCABQ109 SVCABQ115 SVCABQ119 SVCABQ121 SVCABQ123 SVCPHX106 SVCPHX110 SVCPHX112 SVCPHX118 "
        "SVCPHX120 SVCPHX124"
    )),
    ("HBR", "HBR", "HEBRIDEAN AIR SERVICES"): ("DCT", "HBR", stations(
        "BEBSYY502 BEBSYY504 CSAOBN211 CSAOBN307 CSATRE301 OBNCOL201 OBNCOL211 OBNTRE207 OBNTRE307 "
        "SYYBEB501 SYYBEB503 TRECOL207 TREOBN201 TREOBN301"
    )),
    ("K3", "TQN", "TAQUAN AIR"): ("K3", "K3", stations(
        "KTBKTN71 KTNHYG92 KTNKTB70 KTNKTB72 KTNMTM18 KTNMTM108 KTNMTM118 KTNMTM120 MTMKTN19 "
        "MTMKTN109 MTMKTN119 MTMKTN121"
    )),
    ("5U", "TGU", "TAG"): ("5U", "5U", stations(
        "BZEGUA803 GUABZE804 GUAPBR714 GUARTB413 GUASAP320 GUASAP322 PBRGUA713 RTBGUA414"
    )),
    ("QI", "IAN", "IBOM AIR"): ("QI", "QI", stations(
        "ABVQUO521 ABVQUO523 ABVQUO525 ABVQUO529 ACCQUO126 ACCQUO641 ACCQUO645 LOSQUO512 LOSQUO514 "
        "LOSQUO516 QUOABV520 QUOABV522 QUOABV528 QUOABV641 QUOACC125 QUOACC640 QUOACC644 QUOLOS511 "
        "QUOLOS513 QUOLOS515"
    )),
    ("SH", "CGS", "SOLITAIR"): ("SH", "SH", stations(
        "BWTKNS876 BWTKNS894 BWTKNS898 BWTLST899 KNSBWT875 KNSBWT893 KNSBWT897 KNSBWT899 KNSLST877 "
        "KNSLST895 KNSLST899 KNSMEB923 KNSMEB927 MEBKNS922 MEBKNS926"
    )),
    ("OL", "PAO", "SAMOA AIRWAYS"): ("OL", "OL", stations(
        "FGIPPG218 FGIPPG222 FGIPPG224 FGIPPG226 FGIPPG228 OFUPPG141 PPGAPW319 PPGAPW321 PPGAPW323 "
        "PPGFGI219 PPGFGI223 PPGFGI225 PPGFGI227 PPGFGI229 PPGOFU140"
    )),
    ("", "QLK", "QANTASLINK"): ("QLK", "QF", stations(
        "CCKPER372 CCKXCH373 PERCCK373 PERXCH371 XCHCCK371"
    )),
    ("4B", "BTQ", "BOUTIQUE AIR"): ("4B", "4B", stations(
        "BOSMSS862 BOSMSS864 BOSMSS866 MSSBOS861 MSSBOS863 MSSBOS865 PDTPDX351 PDTPDX353 PDTPDX355 "
        "PDXPDT352 PDXPDT354 PDXPDT356"
    )),
    ("JB", "JBA", "HELIJET INTERNATIONAL"): ("JB", "JB", stations(
        "CXHYWH701 CXHYWH703 CXHYWH705 CXHYWH709 CXHYWH711 CXHYWH713 CXHYWH717 CXHYWH719 CXHYWH723 "
        "CXHYWH725 CXHYWH727 CXHYWH781 CXHYWH783 CXHYWH785 CXHYWH787 CXHYWH789 CXHYWH851 CXHZNA903 "
        "CXHZNA905 CXHZNA907 CXHZNA909 CXHZNA911 CXHZNA913 CXHZNA981 CXHZNA983 CXHZNA985 CXHZNA987 "
        "CXHZNA989 YWHCXH700 YWHCXH702 YWHCXH706 YWHCXH708 YWHCXH710 YWHCXH714 YWHCXH716 YWHCXH718 "
        "YWHCXH722 YWHCXH724 YWHCXH726 YWHCXH782 YWHCXH784 YWHCXH786 YWHCXH788 YWHCXH790 YWHCXH862"
    )),
}

# A blank carrier has no usable commercial prefix. Require a separately
# published nonstop timetable match down to BOTH local clocks and weekday.
# Keep the original numeric component and never synthesize additional flights.
_TIMETABLE_IDS = {
    # (origin + destination, number, scheduled local departure, arrival): (carrier, operating weekdays)
    ("JNUAGN", "101", "08:30", "09:10"): ("J5", "123456"),
    ("JNUAGN", "103", "10:00", "10:40"): ("J5", "7"),
    ("JNUAGN", "107", "13:30", "14:05"): ("J5", "1234567"),
    ("AGNJNU", "104", "10:55", "11:35"): ("J5", "7"),
    ("AGNJNU", "108", "14:20", "15:00"): ("J5", "1234567"),
    ("JNUTKE", "105", "11:30", "12:00"): ("J5", "25"),
    ("TKEJNU", "106", "12:15", "12:45"): ("J5", "25"),
    ("JNUHNH", "201", "08:45", "09:05"): ("J5", "123456"),
    ("HNHJNU", "1202", "10:20", "10:40"): ("J5", "7"),
    ("HNHJNU", "210", "14:35", "14:55"): ("J5", "7"),
    ("JNUGST", "301", "09:00", "09:25"): ("J5", "123456"),
    ("JNUGST", "303", "11:30", "11:55"): ("J5", "7"),
    ("JNUGST", "207", "13:30", "13:55"): ("J5", "123456"),
    ("GSTJNU", "302", "09:40", "10:05"): ("J5", "123456"),
    ("GSTJNU", "304", "12:10", "12:35"): ("J5", "7"),
    ("JNUHNS", "401", "09:01", "09:35"): ("J5", "123456"),
    ("JNUHNS", "407", "13:30", "14:05"): ("J5", "1234567"),
    ("HNSJNU", "402", "09:50", "10:25"): ("J5", "123456"),
    ("HNSJNU", "408", "14:20", "14:55"): ("J5", "1234567"),
    ("JNUKAE", "601", "08:30", "09:25"): ("J5", "1234567"),
    ("KAEJNU", "602", "09:40", "10:35"): ("J5", "1234567"),
    ("JNUKLW", "607", "10:00", "11:15"): ("J5", "1234567"),
    ("KLWJNU", "608", "08:30", "09:45"): ("J5", "1234567"),
    ("JNUSGY", "507", "13:00", "13:40"): ("J5", "1234567"),
    ("HNSSGY", "501", "09:50", "10:05"): ("J5", "1234567"),
    ("JNUPEC", "803", "11:00", "11:45"): ("J5", "123456"),
    ("SITKAE", "619", "13:00", "13:30"): ("J5", "123457"),
    ("KAESIT", "620", "13:45", "14:15"): ("J5", "123457"),
    ("KLWSIT", "626", "13:15", "14:10"): ("J5", "123457"),
    ("SITKLW", "625", "14:20", "15:15"): ("J5", "123457"),
    ("KTNKLW", "2501", "09:00", "10:00"): ("I4", "1234567"),
    ("KTNKLW", "2503", "13:00", "13:30"): ("I4", "1234567"),
    ("KTNKLW", "2505", "17:30", "18:00"): ("I4", "1234567"),
    ("KLWKTN", "2500", "07:00", "07:30"): ("I4", "1234567"),
    ("KLWKTN", "2502", "10:30", "11:00"): ("I4", "1234567"),
    ("KLWKTN", "2504", "15:00", "15:30"): ("I4", "1234567"),
    ("BNEARM", "883", "08:45", "10:55"): ("FC", "2345"),
    ("ARMBNE", "884", "11:25", "11:35"): ("FC", "2345"),
    ("BNECFS", "551", "16:30", "18:35"): ("FC", "1234567"),
    ("CFSBNE", "552", "07:55", "08:00"): ("FC", "1234567"),
    ("BNETMW", "661", "16:45", "19:05"): ("FC", "123457"),
    ("TMWBNE", "662", "07:10", "07:30"): ("FC", "12345"),
    ("BNEDBO", "991", "07:15", "10:10"): ("FC", "5"),
    ("DBOBNE", "994", "15:35", "16:20"): ("FC", "5"),
    ("DBOMEL", "992", "10:40", "12:35"): ("FC", "5"),
    ("MELDBO", "993", "13:20", "15:05"): ("FC", "5"),
    ("BNEOAG", "331", "07:25", "10:30"): ("FC", "5"),
    ("OAGMEL", "332", "11:00", "12:45"): ("FC", "5"),
    ("MELOAG", "333", "13:30", "15:05"): ("FC", "5"),
}
# fmt: on


def gap_week(day):
    return day.year == 2026 and day.month == 12 and 7 <= day.day <= 13


def unnamed_identity(airline, flight, pair, departure, arr, time_mode):
    if time_mode != "local" or not gap_week(departure):
        return None
    if text(airline.get("name")) != "EMPTY" or airline.get("iataCode") or airline.get("icaoCode"):
        return None
    if flight.get("iataNumber") or flight.get("icaoNumber") or not arr.get("scheduledTime"):
        return None
    number = text(flight.get("number"))
    if not number or departure.second or departure.microsecond:
        return None
    arrival = scheduled(arr["scheduledTime"], "", "local")
    if arrival.date() != departure.date() or arrival.second or arrival.microsecond:
        return None
    key = ("".join(pair), number, departure.strftime("%H:%M"), arrival.strftime("%H:%M"))
    row = _TIMETABLE_IDS.get(key)
    if row and str(departure.isoweekday()) in row[1]:
        return row[0], row[0] + number
    return None


def reviewed_identity(airline, flight, refs, pair, local):
    """Apply period- and market-specific corrections to one provider identity."""
    if not (date(2026, 12, 1) <= local <= date(2026, 12, 31)):
        return None
    iata, icao = text(airline.get("iataCode")), text(airline.get("icaoCode"))
    name = text(airline.get("name"))
    country, other = (refs.airports[c].get("country") for c in pair)
    if country and country == other and (iata, icao) in _NO_LOCAL_SALE.get(country, ()):
        raise Skip("domestic_restricted_sector")
    digits = text(flight.get("number"))
    if not digits.isascii() or not digits.isdigit() or len(digits) > 4 or not int(digits):
        return None
    number = str(int(digits))
    commercial = text(flight.get("iataNumber"))
    if not icao or text(flight.get("icaoNumber")) != icao + digits:
        return None
    if (iata and commercial != iata + digits) or (not iata and commercial):
        return None
    if gap_week(local):
        profile = _GAP_IDENTITIES.get((iata, icao, name))
        if profile and pair[0] + pair[1] + number in profile[2]:
            return profile[0], profile[1] + number
    reviewed = passenger_identity((iata, icao, name), pair, (country, other), number)
    if reviewed:
        return reviewed
    sector = "-".join(sorted(pair))
    if country == other == "AU":
        if (iata, icao) == ("ON", "RON") and re.fullmatch(r"7[0-9]{3}", number):
            raise Skip("domestic_restricted_sector")
        # QantasLink entries omit both IATA fields. The commercial designator
        # is QF, including the National Jet Systems A220 service on SYD–MEL.
        link = not iata and icao == "QLK" and name == "QANTASLINK"
        if link or (iata, icao) == ("QF", "QFA"):
            if number in _QJE_NUMBERS.get(pair, ()):
                return "QJE", "QF" + number
            if (link and re.fullmatch(r"(?:12|1[4-9]|2[0-6])[0-9]{2}", number)) or (
                sector == "SYD-WGA" and number in {"2636", "2638"}
            ):
                return "QLK", "QF" + number
    if country == other == "CN":
        # Y8 74xx mixed/cargo services are not on this narrow passenger list.
        if (
            (iata, icao, name) == ("Y8", "YZR", "SUPARNA AIRLINES")
            and re.fullmatch(r"75[0-9]{2}", number)
            and set(pair) & {"PVG", "SHA"}
        ):
            return "Y8", "Y8" + number
        if (
            sector == "DLC-PVG"
            and number in {"8912", "8954"}
            and (iata, icao) in {("", "CCD"), ("CA", "CCA")}
        ):
            return "CCD", "CA" + number
    # The code table uses APO after the FAA change (docs/carriers.md).
    if (iata, icao, name, sector, number) == ("P4", "APK", "AIR PEACE", "ABV-LHR", "7577"):
        return "P4", "P47577"
    # Two plan-only aliases in the sampled week duplicate the operator's
    # timed report of GK35/36 at precisely the same local departure minute.
    # Do not infer that other 7xxx service numbers follow this convention.
    if (iata, icao) == ("GK", "JJP") and (
        (pair, local, number) == (("NRT", "PVG"), date(2026, 12, 7), "7035")
        or (pair, local, number) == (("PVG", "NRT"), date(2026, 12, 8), "7036")
    ):
        return "GK", "GK" + number[2:]
    if (iata, icao) == ("JQ", "JST"):
        # GK/JJP, not the Australian JQ/JST, flies the Japanese domestic
        # sectors and these specific short-haul services. Keep JQ10/JQ26.
        domestic = country == other == "JP" and re.fullmatch(r"[1-8][0-9]{2}", number)
        routes = {
            "NRT-TPE": {"11", "12", "13", "14"},
            "KIX-TPE": {"49", "50", "53", "54"},
            "KHH-NRT": {"17", "18"},
            "HKG-NRT": {"27", "28"},
            "MNL-NRT": {"41", "42"},
            "NRT-PVG": {"35", "36"},
        }
        if domestic or number in routes.get(sector, ()):
            return "GK", "GK" + number
        if sector in routes and number.startswith("79") and len(number) == 4:
            raise Skip("unconfirmed_group_service")
    if number in _LOCAL_OPERATORS.get((iata, icao, sector, name), ()):
        return icao, iata + number
    alias = _REVIEWED_NUMBERS.get((iata, icao, sector))
    if alias and number in alias[1] and alias[0] in refs.operators:
        return alias[0], alias[0] + number
    return None


def operator_and_number(airline, flight, refs: References, pair=None, local=None):
    if pair and local:
        match = reviewed_identity(airline, flight, refs, pair, local)
        if match:
            return match
    iata, icao = text(airline.get("iataCode")), text(airline.get("icaoCode"))
    choices = refs.operators.get(iata, set())
    if not choices or (icao and icao not in choices) or (not icao and len(choices) > 1):
        raise Skip("unconfirmed_passenger_operator")
    published = text(flight.get("iataNumber")).replace(" ", "")
    if published and not published.startswith(iata):
        raise Skip("operator_mismatch")
    raw = flight.get("number")
    number = service_number(published[2:] if published else raw)
    if raw not in (None, "") and service_number(raw) != number:
        raise Skip("number_mismatch")
    return iata, iata + number


def flag(value) -> bool:
    return value == 1 or text(value) in {"TRUE", "YES", "Y", "1"}


def service_class(row, flight) -> bool:
    supplied = False
    for obj in (row, flight):
        if obj.get("via") or obj.get("stops") not in (None, "", "0", 0):
            raise Skip("not_a_nonstop_leg")
        if (
            flag(obj.get("isCargo"))
            or flag(obj.get("isCharter"))
            or ("bookable" in obj and not flag(obj["bookable"]))
        ):
            raise Skip("excluded_service")
        for field in ("serviceType", "service"):
            if obj.get(field) not in (None, ""):
                if text(obj[field]) not in {"J", "S", "SCHEDULED_PASSENGER", "SCHEDULED PASSENGER"}:
                    raise Skip("excluded_service")
                supplied = True
    return supplied


def equipment(row, flight, airline: str, verified: bool) -> str:
    # Aircraft is optional and absent in the provider's public history example.
    # Do not convert tail numbers, IATA equipment codes or ATC callsigns to ICAO.
    info = row.get("aircraft")
    detail = [info] if isinstance(info, str) else []
    aircraft = info if isinstance(info, dict) else {}
    for d in (row, flight, aircraft):
        detail.extend(
            [d.get("model"), d.get("aircraftType"), d.get("iataAircraft"), d.get("equipment")]
        )
    detail.extend([aircraft.get("name"), aircraft.get("iataCode"), aircraft.get("type")])
    codes = {
        text(v)
        for v in (
            aircraft.get("icaoCode"),
            aircraft.get("icaoAircraft"),
            aircraft.get("icao"),
            row.get("aircraftIcao"),
            flight.get("aircraftIcao"),
        )
        if v
    }
    if any(CARGO.search(text(v)) for v in [*detail, *codes]):
        raise Skip("excluded_aircraft")
    if len(codes) > 1 or codes - PASSENGER_TYPES:
        raise Skip("unrecognized_aircraft")
    code = next(iter(codes), "")
    if not verified and any(
        text(value) in AMBIGUOUS_TYPES or (airline, text(value)) in MIXED_EQUIPMENT
        for value in [code, *detail]
    ):
        raise Skip("mixed_fleet")
    return code


def departed(dep):
    """Only the presence of a valid departure timestamp is used, never its time."""
    for field in ("actualRunway", "actualTime"):
        raw = text(dep.get(field))
        if ISO_TIME.fullmatch(raw):
            try:
                datetime.fromisoformat(raw)
                return True
            except ValueError:
                continue
    return False


def candidate(
    row,
    refs: References,
    start: date,
    end: date,
    time_mode: str,
    include_scheduled=False,
    audit: Counter | None = None,
):
    if not isinstance(row, dict):
        raise Skip("malformed_row")
    if row.get("codeshared") is not None or any(
        row.get(k) for k in ("codeshare", "codeShared", "codeshares")
    ):
        raise Skip("marketing")
    dep, arr, airline, flight = (row.get(k) for k in ("departure", "arrival", "airline", "flight"))
    if not all(isinstance(obj, dict) for obj in (dep, arr, airline, flight)):
        raise Skip("malformed_row")
    status = text(row.get("status"))
    cancelled = status in {"CANCELLED", "CANCELED"} or any(
        flag(obj[field])
        for obj in (row, flight, dep, arr)
        for field in ("cancelled", "canceled", "isCancelled", "isCanceled")
        if field in obj
    )
    if cancelled:
        movement = "cancelled"
    elif status == "LANDED":
        movement = "landed"
    elif status == "ACTIVE" and departed(dep):
        movement = "departed"
    elif include_scheduled and status in {"ACTIVE", "SCHEDULED"}:
        movement = "plan"
    else:
        raise Skip("active_without_departure" if status == "ACTIVE" else "other_status")
    origin, dest = text(dep.get("iataCode")), text(arr.get("iataCode"))
    if origin == dest or origin not in refs.airports or dest not in refs.airports:
        raise Skip("invalid_airports")
    used_alias = False
    for obj, code in ((dep, origin), (arr, dest)):
        icao = text(obj.get("icaoCode"))
        if icao and refs.airports[code]["icao"] and refs.airports[code]["icao"] != icao:
            if (code, icao) not in refs.airport_aliases:
                raise Skip("airport_code_mismatch")
            used_alias = True
    pair = origin, dest
    if pair not in refs.markets and pair not in refs.nonstop and pair not in SUPPLEMENTAL_SERVICES:
        raise Skip("unconfirmed_passenger_market")
    departure = scheduled(dep.get("scheduledTime"), refs.airports[origin]["tz"], time_mode)
    local = departure.date()
    if used_alias and (local.year, local.month) != (2026, 12):
        raise Skip("airport_code_mismatch")
    if not start <= local <= end:
        raise Skip("outside_dates")
    recovered = unnamed_identity(airline, flight, pair, departure, arr, time_mode)
    operator, number = recovered or operator_and_number(airline, flight, refs, pair, local)
    if pair in SUPPLEMENTAL_SERVICES and number not in SUPPLEMENTAL_SERVICES[pair]:
        raise Skip("unconfirmed_passenger_product")
    if cancelled:
        raise Skip("cancelled", (local.isoformat(), origin, dest, number))
    arrival, offset = "", None
    if arr.get("scheduledTime") not in (None, ""):
        stamp = scheduled(arr["scheduledTime"], refs.airports[dest]["tz"], time_mode)
        offset = (stamp.date() - local).days
        if not -1 <= offset <= 3:
            raise Skip("invalid_arrival_day")
        arrival = stamp.strftime("%H:%M")
    key = (*pair, number, local)
    if key in refs.through:
        raise Skip("not_a_nonstop_leg")
    verified = key in refs.verified
    if MIXED_NUMBER.fullmatch(number) and not verified:
        raise Skip("mixed_number")
    if (
        not verified
        and (
            date(2026, 9, 21) <= local <= date(2026, 9, 27)
            or date(2026, 12, 7) <= local <= date(2026, 12, 13)
        )
        and REVIEWED_CARGO_RISK.fullmatch(number)
    ):
        raise Skip("dated_freighter_risk")
    try:
        if EXCLUDED_NAME.search(text(airline.get("name"))):
            raise Skip("excluded_operator_name")
        explicit = service_class(row, flight)
        aircraft = equipment(row, flight, operator, verified)
    except Skip as reject:
        # A second response may omit the very flag that disqualified this
        # movement. The less detailed response must not reinstate it.
        raise Skip(reject.args[0], (local.isoformat(), origin, dest, number)) from None
    evidence = "matched" if verified else "service" if explicit else "inferred"
    if used_alias and audit is not None:
        audit["airport_alias_rows"] += 1
    return (
        local.isoformat(),
        origin,
        dest,
        number,
        operator,
        departure.strftime("%H:%M"),
        arrival,
        offset,
        aircraft,
        evidence,
        movement,
    )


# Keep only the approved fields on disk. This temporary index bounds memory for
# batches with millions of rows and resolves overlaps between airport responses.
SCHEMA = """
CREATE TABLE flights (
    day TEXT, origin TEXT, dest TEXT, num TEXT, operator TEXT, dep TEXT,
    arr TEXT, offset INTEGER, aircraft TEXT, evidence TEXT, movement TEXT,
    copies INTEGER DEFAULT 1, conflict INTEGER DEFAULT 0,
    PRIMARY KEY (day, origin, dest, num, movement)
) WITHOUT ROWID
"""
INSERT = """
INSERT INTO flights(day, origin, dest, num, operator, dep, arr, offset, aircraft, evidence, movement)
VALUES (?,?,?,?,?,?,?,?,?,?,?)
ON CONFLICT DO UPDATE SET
    copies = copies + 1,
    conflict = conflict OR operator != excluded.operator OR dep != excluded.dep
               OR (arr != '' AND excluded.arr != '' AND (arr != excluded.arr OR offset != excluded.offset))
               OR (aircraft != '' AND excluded.aircraft != '' AND aircraft != excluded.aircraft),
    arr = max(arr, excluded.arr),
    offset = coalesce(offset, excluded.offset),
    aircraft = max(aircraft, excluded.aircraft),
    evidence = CASE WHEN evidence='inferred' THEN excluded.evidence ELSE evidence END
"""


def clean_row(record, time_mode, emit_evidence=False):
    day, origin, dest, number, operator, dep, arr, offset, aircraft, evidence, movement = record
    row = {
        "date": day,
        "from": origin,
        "to": dest,
        "number": number,
        "airline": operator,
        "departs": dep,
        "type": aircraft,
        "role": "operating",
        "bookable": True,
        "service": "scheduled_passenger",
        "complete": False,
        "quality": "licensed",
        "sourceTitle": f"Aviation Edge · flightsHistory · {movement} · partial · {evidence} · {time_mode}",
        "sourceUrl": SOURCE,
    }
    if arr:
        row.update(arrives=arr, arrivalDay=offset)
    if emit_evidence:
        row["evidence"] = movement
    return row


def files_for(paths: list[Path]) -> list[Path]:
    result = set()
    for item in paths:
        source = Path(item)
        if str(source).startswith(("\\\\", "//")) or "://" in str(source):
            raise ValueError("Use local history files only")
        parts = source.parts
        wildcard = next((i for i, part in enumerate(parts) if "*" in part or "?" in part), None)
        if wildcard is None:
            options = [source]
        else:
            directory = Path(*parts[:wildcard])
            pattern = Path(*parts[wildcard:]).as_posix()
            options = list(directory.glob(pattern))
        if not options:
            raise ValueError("An input pattern matched no files")
        for file in options:
            path = file.resolve()
            if (
                not path.name.lower().endswith((".json", ".json.gz"))
                or path.name.startswith(".")
                or SECRET_FILE.search(path.name)
                or not path.is_file()
            ):
                raise ValueError("Expected explicit, local history .json or .json.gz files")
            result.add(path)
    if not result:
        raise ValueError("No input files")
    return sorted(result)


def load_batch(db, paths, refs, start, end, time_mode, counts, include_scheduled=False):
    db.execute(
        "CREATE TABLE barred(day,origin,dest,num,PRIMARY KEY(day,origin,dest,num)) WITHOUT ROWID"
    )
    db.execute(
        "CREATE TABLE cancelled(day,origin,dest,num,PRIMARY KEY(day,origin,dest,num)) WITHOUT ROWID"
    )

    def collect(items):
        for item in items:
            counts["input_rows"] += 1
            try:
                yield candidate(item, refs, start, end, time_mode, include_scheduled, counts)
            except Skip as skip:
                counts[skip.args[0]] += 1
                if len(skip.args) > 1:
                    if skip.args[0] == "cancelled":
                        db.execute("INSERT OR IGNORE INTO cancelled VALUES(?,?,?,?)", skip.args[1])
                    else:
                        db.execute("INSERT OR IGNORE INTO barred VALUES(?,?,?,?)", skip.args[1])

    for index, file in enumerate(paths, 1):
        try:
            opener = gzip.open if file.name.lower().endswith(".gz") else open
            with opener(file, "rt", encoding="utf-8-sig") as stream:
                rows = json.load(stream)
        except (ValueError, OSError, EOFError) as exc:
            raise ValueError(f"Invalid history input #{index}") from exc
        if not isinstance(rows, list):
            raise ValueError(f"History input #{index} must contain a response array")  # noqa: TRY004
        db.executemany(INSERT, collect(rows))
        del rows


def write_rows(db, staged: Path, time_mode: str, counts: Counter, emit_evidence=False):
    db.execute("UPDATE flights SET conflict=1 WHERE (day,origin,dest,num) IN (SELECT * FROM barred)")
    db.execute("""UPDATE flights SET conflict=2 WHERE movement='plan'
                  AND (day,origin,dest,num) IN (SELECT * FROM cancelled)""")
    sql = """SELECT day,origin,dest,num,operator,dep,arr,offset,aircraft,evidence,movement,copies,conflict
             FROM flights ORDER BY day,origin,dest,num,movement"""
    with staged.open("w", encoding="utf-8", newline="\n") as stream:
        # One record per evidence class. The strongest report wins as a whole,
        # including its scheduled clock. Equal-strength disputes are quarantined.
        for _, records in groupby(db.execute(sql), key=lambda r: r[:4]):
            choices = list(records)
            winner = max(choices, key=lambda r: STRENGTH[r[10]])
            copies = sum(r[11] for r in choices)
            if winner[12] == 2:
                counts["cancelled_plans"] += copies
                continue
            if winner[12]:
                counts["conflicting_keys"] += 1
                counts["conflicting_rows"] += copies
                continue
            counts["duplicates"] += copies - 1
            counts["superseded"] += copies - winner[11]
            record = winner[:11]
            row = clean_row(record, time_mode, emit_evidence)
            counts["retained"] += 1
            counts["planned_only" if record[-1] == "plan" else record[-1]] += 1
            counts[record[-2]] += 1
            counts["no_type"] += not row["type"]
            counts["no_arrival"] += "arrives" not in row
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def normalize(
    inputs: list[Path],
    output: Path,
    start: date,
    end: date,
    time_mode: str = "local",
    include_scheduled: bool = False,
    emit_evidence: bool = False,
) -> dict:
    """Stage only partial historical candidates. No credentials or API calls are needed."""
    if time_mode not in ("local", "utc") or start > end:
        raise ValueError("Expected local/utc and a non-decreasing date range")
    if str(output).startswith(("\\\\", "//")):
        raise ValueError("Use a private local output file")
    output = Path(output).resolve()
    if output.is_relative_to(ROOT) and not output.is_relative_to(ROOT / "data/aviation-edge"):
        raise ValueError("In-repo output must be under data/aviation-edge, outside public and dist")
    if output.suffix.lower() not in (".jsonl", ".ndjson"):
        raise ValueError("Write .jsonl or .ndjson to a local staging path")
    paths = files_for(inputs)
    refs = references()
    counts = Counter(
        dict.fromkeys(
            (
                "input_rows",
                "retained",
                "airport_alias_rows",
                "matched",
                "service",
                "inferred",
                "landed",
                "departed",
                "planned_only",
                "conflicting_keys",
                "conflicting_rows",
                "cancelled_plans",
                "duplicates",
                "superseded",
            ),
            0,
        )
    )
    output.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with TemporaryDirectory(prefix=".airatlas-", dir=output.parent) as work:
        staged = Path(work) / "rows.jsonl"
        db = sqlite3.connect(Path(work) / "eligible.sqlite")
        try:
            db.execute(SCHEMA)
            load_batch(db, paths, refs, start, end, time_mode, counts, include_scheduled)
            write_rows(db, staged, time_mode, counts, emit_evidence)
        finally:
            db.close()
        if not counts["retained"]:
            raise ValueError(
                f"No eligible history. Existing output was preserved. {json.dumps(counts)}"
            )
        staged.replace(output)
    return {
        "files": len(paths),
        "start": str(start),
        "end": str(end),
        "time_mode": time_mode,
        "include_scheduled": include_scheduled,
        "emit_evidence": emit_evidence,
        "coverage": "partial",
        "network_date": refs.network_date,
        **counts,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs", type=Path, nargs="+", help="local response files or quoted **/*.json.gz globs"
    )
    parser.add_argument(
        "--start", required=True, type=date.fromisoformat, help="first local departure date"
    )
    parser.add_argument(
        "--end", required=True, type=date.fromisoformat, help="last local departure date"
    )
    parser.add_argument("--time-mode", choices=("local", "utc"), default="local")
    parser.add_argument(
        "--include-scheduled",
        action="store_true",
        help="also retain filtered active/scheduled rows without departure evidence",
    )
    parser.add_argument(
        "--emit-evidence",
        action="store_true",
        help="add a nonstandard evidence field for local analysis",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="output.jsonl in data/aviation-edge or an external staging path",
    )
    args = parser.parse_args(argv)
    try:
        report = normalize(
            args.inputs,
            args.output,
            args.start,
            args.end,
            args.time_mode,
            args.include_scheduled,
            args.emit_evidence,
        )
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
