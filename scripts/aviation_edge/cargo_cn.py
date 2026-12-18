"""Conservative Chinese mixed-fleet checks for the December 2026 passenger sample.

No network, credentials or private files are needed. A negative result means
unclassified, not a positive identification of passenger service. See
docs/cargo-cn.md for evidence, scope and exceptions.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_AIRPORT = re.compile(r"[A-Z]{3}")
_NUMBER = re.compile(r"([A-Z0-9]{2}|[A-Z]{3})([0-9]{1,4})([A-Z]?)")
_IDENTIFIERS = {
    "CCA": "CA",
    "CSN": "CZ",
    "CPA": "CX",
    "CAL": "CI",
    "EVA": "BR",
    "YZR": "Y8",
    "CSC": "3U",
    "CDG": "SC",
    "DLH": "LH",
    "CKK": "CK",
    "CSS": "O3",
    "CYZ": "CF",
    "HKC": "RH",
    "JDL": "JG",
    "CES": "MU",
    "CSH": "FM",
}
_FREIGHT_ONLY = frozenset({"CAO", "CSG", "CK", "O3", "CF", "RH", "JG", "GEC"})
_FREIGHT_NAME = re.compile(
    r"\b(?:CARGO|FREIGHT|FREIGHTER|KARGO)\b|货运|貨運|貨物|货物|"
    r"^(?:SF AIRLINES|CHINA POSTAL AIRLINES|JDL AIRLINES|MSC AIR)$"
)
_FREIGHT_TERMINAL = re.compile(r"(?:CARGO|FREIGHT)(?: TERMINAL| CENTRE| CENTER)?|货站|貨站")
_MAINLAND_HUBS = frozenset(
    [
        "PVG",
        "PEK",
        "CAN",
        "SZX",
        "CTU",
        "TFU",
        "CKG",
        "URC",
        "HRB",
        "TNA",
        "NKG",
        "TYN",
        "CGO",
        "NNG",
        "KHN",
        "NTG",
        "XMN",
        "TAO",
        "HIA",
    ]
)
_NORTH_AMERICA = frozenset(
    ["ANC", "LAX", "SEA", "ORD", "JFK", "MIA", "SFO", "DFW", "BOS", "IAD", "ATL", "YVR", "YYZ", "NLU"]
)
_EUROPE = frozenset(
    ["FRA", "AMS", "CDG", "LGG", "MAD", "ARN", "IST", "PIK", "STN", "BUD", "HEL", "SVO", "LHR", "KTW"]
)
_ASIA = frozenset(
    [
        "TPE",
        "HKG",
        "KIX",
        "NRT",
        "NGO",
        "BKK",
        "ICN",
        "SGN",
        "MNL",
        "CRK",
        "CEB",
        "PEN",
        "SIN",
        "CGK",
        "HAN",
        "BLR",
        "BOM",
        "DEL",
        "MAA",
        "KUL",
        "RGN",
    ]
)
_OVERSEAS = _NORTH_AMERICA | _EUROPE | _ASIA | {"SYD", "NQZ", "NMI"}


def _upper(value):
    return str(value or "").strip().upper()


@lru_cache(maxsize=1)
def _passengers():
    """Protect exact passenger numbers and directions, including first legs."""
    result = set()
    for path in (_ROOT / "data" / "verified").glob("*/schedules.json"):
        data = json.loads(path.read_bytes())
        for route in data["routes"]:
            origin, dest = route["from"], route["to"]
            for f in route["flights"]:
                result.add((origin, dest, f["number"]))
                if f.get("via"):
                    result.add((origin, f["via"][0], f["number"]))
    return frozenset(result)


def _mixed(carrier: str, number: int, origin: str, dest: str) -> str | None:
    """December 2026 exclusion candidates. Keep ranges tied to relevant markets."""
    pair = {origin, dest}
    cross = bool(pair & _MAINLAND_HUBS and pair & _OVERSEAS)
    if carrier == "CA":
        if cross and (
            1000 <= number <= 1099
            or 1150 <= number <= 1199
            or 3000 <= number <= 3200
            or 8410 <= number <= 8449
        ):
            return "air_china_international"
        if pair <= {"PEK", "PVG", "CAN", "CTU"} and number in {
            1014,
            1042,
            1044,
            1045,
            1054,
            1058,
            3045,
            3121,
            3153,
            8443,
        }:
            return "air_china_positioning"
    if carrier == "CZ":
        if cross and (2500 <= number <= 2699 or 410 <= number <= 499):
            return "china_southern_international"
        if pair & _NORTH_AMERICA and pair & _MAINLAND_HUBS and number == 5207:
            return "china_southern_anc"
        if (pair == {"CAN", "CKG"} and number in {457, 459, 2517}) or (
            pair == {"PVG", "HRB"} and number == 2527
        ):
            return "china_southern_positioning"
    if carrier == "BR" and "TPE" in pair and (600 <= number <= 699 or 6000 <= number <= 6999):
        return "eva_freighter"
    if (
        carrier == "CI"
        and "TPE" in pair
        and (
            5000 <= number <= 5999 or number in {6595, 6596, 6651, 6653, 6654} or 6840 <= number <= 6889
        )
    ):
        return "china_airlines_freighter"
    if (
        carrier == "CX"
        and pair & {"HKG", "PVG", "TPE", "CGO"}
        and (
            1 <= number <= 99
            or 2000 <= number <= 2099
            or 3000 <= number <= 3299
            or number in {3349, 3407, 3511, 3512, 3682}
        )
    ):
        return "cathay_freighter"
    if carrier == "Y8" and cross and 7400 <= number <= 7499:
        return "suparna_international"
    if carrier == "SC" and cross and 2400 <= number <= 2499:
        return "shandong_international"
    if (
        carrier == "3U"
        and 9000 <= number <= 9099
        and (
            cross
            or (
                pair <= _MAINLAND_HUBS | {"EHU", "HGH"}
                and number
                in {
                    9051,
                    9052,
                    9053,
                    9077,
                    9081,
                    9082,
                    9095,
                    9096,
                }
            )
        )
    ):
        return "sichuan_freighter"
    if carrier == "LH" and pair == {"PVG", "LAX"} and number == 8405:
        return "lufthansa_cargo_pvg_lax"
    return None


def reason(
    airline_iata,
    flight_number_with_prefix,
    from_iata,
    to_iata,
    *,
    airline_name=None,
    departure_terminal=None,
    arrival_terminal=None,
):
    """Return a reason for passenger-feed quarantine, otherwise None."""
    op = _upper(airline_iata)
    op = _IDENTIFIERS.get(op, op)
    a, b = _upper(from_iata), _upper(to_iata)
    if not _AIRPORT.fullmatch(a) or not _AIRPORT.fullmatch(b) or a == b:
        return None
    if op in _FREIGHT_ONLY:
        return "dedicated_freight_operator"
    if _FREIGHT_NAME.search(_upper(airline_name)):
        return "dedicated_freight_name"
    if any(_FREIGHT_TERMINAL.fullmatch(_upper(t)) for t in (departure_terminal, arrival_terminal)):
        return "explicit_freight_terminal"
    parsed = _NUMBER.fullmatch(_upper(flight_number_with_prefix).replace(" ", ""))
    if not parsed or _IDENTIFIERS.get(parsed[1], parsed[1]) != op:
        return None
    n = int(parsed[2])
    rule = _mixed(op, n, a, b)
    if not rule:
        return None
    if (a, b, f"{op}{n}{parsed[3]}") in _passengers():
        return None
    return rule


def exclude(airline_iata, flight_number_with_prefix, from_iata, to_iata, **metadata) -> bool:
    """Exclude high-risk freight movements from the passenger feed.

    >>> [exclude(n[:2], n, "pvg", "lax") for n in ("CA8417", "CA1069", "CZ2511", "CZ2513")]
    [True, True, True, True]
    >>> [exclude(n[:2], n, "PVG", "LAX") for n in ("MU583", "DL38", "UA199")]
    [False, False, False]
    >>> exclude("br", "BR0620", "TPE", "LAX"), exclude("BR", "BR006", "TPE", "LAX")
    (True, False)
    >>> exclude("CX", "CX2662", "DAC", "HKG"), exclude("CA", "CA1111", "PEK", "HET")
    (False, False)
    >>> exclude("", "", "CAN", "LAX", airline_name="China Southern Cargo")
    True
    >>> exclude("NX", "NX991", "BKK", "MFM", departure_terminal="", arrival_terminal="T0")
    False
    """
    return reason(airline_iata, flight_number_with_prefix, from_iata, to_iata, **metadata) is not None
