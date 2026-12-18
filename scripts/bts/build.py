"""Create a separate monthly US DOT T-100 passenger segment comparison.

Python 3.11+, standard library. No weekday or current-week estimates are made.
The checked-in snapshot is a deterministic projection of the month, with rows
retained for all service classes so the passenger filter can be audited.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import html
import io
import json
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import date
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data/bts"
MONTH = "2026-09"
HOST = "https://transtats.bts.gov"
SOURCE = HOST + "/DL_SelectFields.aspx?QO_fu146_anzr=Nv4Pn&gnoyr_VQ=FMG"
TABLE = "T_T100_SEGMENT_ALL_CARRIER.csv"
COLUMNS = (
    "YEAR",
    "MONTH",
    "DATA_SOURCE",
    "CLASS",
    "AIRCRAFT_CONFIG",
    "AIRCRAFT_TYPE",
    "ORIGIN_COUNTRY",
    "ORIGIN",
    "DEST_COUNTRY",
    "DEST",
    "AIRLINE_ID",
    "CARRIER",
    "UNIQUE_CARRIER_NAME",
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "SEATS",
    "PASSENGERS",
)

# DOT aircraft type numbers, not IATA equipment codes. Some categories
# group different ICAO types. Never select a subtype from an airline's fleet.
ICAO = {
    "026": "GA8",
    "036": "C172",
    "040": "DHC2",
    "042": "DHC3",
    "125": "C402",
    "339": "A339",
    "343": "A332",
    "359": "A359",
    "405": "B190",
    "406": "BE20",
    "415": "C208",
    "416": "C208",
    "421": "C408",
    "432": "SB20",
    "449": "D328",
    "479": "PC12",
    "482": "DH8D",
    "485": "DHC6",
    "530": "CRJ7",
    "608": "B712",
    "614": "B738",
    "622": "B752",
    "623": "B753",
    "624": "B764",
    "626": "B763",
    "629": "CRJ2",
    "631": "CRJ7",
    "632": "J328",
    "634": "B739",
    "638": "CRJ9",
    "675": "E145",
    "677": "E170",
    "678": "E190",
    "687": "A333",
    "694": "A320",
    "696": "A332",
    "698": "A319",
    "721": "A21N",
    "722": "A20N",
    "723": "BCS1",
    "724": "BCS3",
    "819": "B744",
    "821": "B748",
    "824": "A339",
    "837": "B78X",
    "838": "B38M",
    "839": "B39M",
    "871": "A343",
    "874": "A346",
    "882": "A388",
    "887": "B788",
    "888": "B739",
    "889": "B789",
    "894": "B38M",
}
FAMILY = {
    "035": ("Cessna Stationair", "other"),
    "194": ("Piper PA-31", "other"),
    "410": ("Turbo Commander", "other"),
    "435": ("Convair", "other"),
    "458": ("Super King Air", "other"),
    "612": ("Boeing 737", "narrow"),
    "627": ("Boeing 777", "wide"),
    "637": ("Boeing 777", "wide"),
    "639": ("CitationJet", "other"),
    "673": ("Embraer E175", "narrow"),
    "699": ("Airbus A321", "narrow"),
    "748": ("Embraer E195", "narrow"),
    "836": ("Airbus A350", "wide"),
}
WIDE = {
    "A332",
    "A333",
    "A339",
    "A343",
    "A346",
    "A359",
    "A388",
    "B744",
    "B748",
    "B763",
    "B764",
    "B788",
    "B789",
    "B78X",
}
OTHER = {
    "GA8",
    "C172",
    "C402",
    "C208",
    "C408",
    "DHC2",
    "DHC3",
    "DHC6",
    "DH8D",
    "D328",
    "SB20",
    "BE20",
    "PC12",
    "B190",
}

# Reporting codes are not necessarily IATA codes. Use the project directory
# where it can resolve an unambiguous operating entity, otherwise keep the
# filer code and publish a label separately.
ALIASES = {
    "07Q": ("Flair", "F8"),
    "8R": ("Edelweiss", "WK"),
    "NOS": ("Neos", "NO"),
    "P3": ("Porter Airlines Inc.", "PTR"),
}


def equipment(number: str) -> tuple[str, str, str]:
    code = ICAO.get(number)
    if code:
        body = "wide" if code in WIDE else ("other" if code in OTHER else "narrow")
        return code, body, ""
    family, body = FAMILY.get(number, ("", "unknown"))
    return "", body, family


def form_fields(page: str) -> dict:
    """Read public form inputs only; the site's legacy HTML has stray end tags."""
    fields = {}
    form = page.partition('id="form1">')[2]
    for control in re.findall(r"<input\s+[^>]+>", form, re.IGNORECASE):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', control))
        name, kind = attrs.get("name", ""), attrs.get("type", "")
        if kind == "hidden" or name == "btnDownload":
            fields[name] = html.unescape(attrs.get("value", ""))
        elif kind == "checkbox" and name.isupper():
            fields[name] = "on"
    return fields


def download(month: str) -> bytes:
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(CookieJar())
    )
    with opener.open(SOURCE, timeout=45) as response:
        fields = form_fields(response.read().decode("utf-8"))
    if not set(COLUMNS).issubset(fields) or "btnDownload" not in fields:
        raise ValueError("Unexpected fields in the TranStats download form")
    fields.update(
        cboGeography="All",
        cboYear=month[:4],
        cboPeriod=str(int(month[5:])),
        chkAllVars="on",
        chkAllGroups="on",
        chkDownloadZip="on",
    )
    request = urllib.request.Request(
        SOURCE,
        data=urllib.parse.urlencode(fields).encode("ascii"),
        headers={"Referer": SOURCE, "Origin": HOST},
    )
    with opener.open(request, timeout=120) as response:
        data = response.read(20_000_001)
        if len(data) > 20_000_000 or not data.startswith(b"PK"):
            raise ValueError("TranStats returned no usable monthly ZIP")
    return data


def project(raw: bytes) -> bytes:
    """Project only columns used here. Preserve original decimal string values."""
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if archive.getinfo(TABLE).file_size > 100_000_000:
            raise ValueError("Unexpected size for a T-100 monthly extract")
        text = archive.read(TABLE).decode("cp1252")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if not set(COLUMNS).issubset(reader.fieldnames or []):
        raise ValueError("Incomplete source table")
    result = io.StringIO(newline="")
    writer = csv.writer(result, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(sorted(tuple(row[k] for k in COLUMNS) for row in reader))
    return result.getvalue().encode("utf-8")


def integer(s: str) -> int:
    if not re.fullmatch(r"\d+(?:\.0+)?", s):
        raise ValueError(f"Invalid count: {s!r}")
    return int(s.partition(".")[0])


def summarize(rows, month: str, network: dict, carriers: set[str]):
    totals = defaultdict(lambda: [0, 0])
    eligible = []
    scheduled = Counter()
    performed = Counter()
    labels = {}
    counts = Counter()
    for row in rows:
        counts["source_rows"] += 1
        if f"{int(row['YEAR']):04}-{int(row['MONTH']):02}" != month:
            raise ValueError("Release contains a different month")
        if "US" not in (row["ORIGIN_COUNTRY"], row["DEST_COUNTRY"]):
            raise ValueError("T-100 record without a US endpoint")
        if row["CLASS"] != "F" or row["AIRCRAFT_CONFIG"] not in {"1", "3", "4"}:
            counts["out_of_scope"] += 1
            continue
        # Foreign-carrier flights between two US airports cannot be assumed
        # to be ticketed domestic services (e.g. diversions or refuelling).
        if row["DATA_SOURCE"] not in {"DU", "IU", "IF"}:
            counts["foreign_domestic_or_unknown"] += 1
            continue
        origin, dest = row["ORIGIN"], row["DEST"]
        if origin == dest or dest not in network.get(origin, set()):
            counts["not_listed"] += 1
            continue
        seats, pax = integer(row["SEATS"]), integer(row["PASSENGERS"])
        departures = integer(row["DEPARTURES_PERFORMED"])
        if not departures or not seats or not pax or pax > seats:
            counts["unconfirmed_passenger_departures"] += 1
            continue
        route = (origin, dest, row["AIRLINE_ID"])
        scheduled[route] += integer(row["DEPARTURES_SCHEDULED"])
        performed[route] += departures
        eligible.append(row)
    for row in eligible:
        origin, dest, airline_id = row["ORIGIN"], row["DEST"], row["AIRLINE_ID"]
        route = (origin, dest, airline_id)
        departures = integer(row["DEPARTURES_PERFORMED"])
        # Some operators don't report scheduled counts. Require repeated
        # operation or a corresponding return rather than a single movement.
        if (
            not scheduled[route]
            and performed[route] < 4
            and not performed[dest, origin, airline_id]
        ):
            counts["unconfirmed_one_way"] += 1
            continue
        carrier = row["CARRIER"]
        if carrier in ALIASES:
            name, mapped = ALIASES[carrier]
            if name.lower() not in row["UNIQUE_CARRIER_NAME"].lower():
                raise ValueError(f"Carrier code {carrier} now has a different meaning")
            carrier = mapped
        if not re.fullmatch("[A-Z0-9]{2,3}", carrier):
            raise ValueError(f"Malformed reporting carrier: {carrier!r}")
        if carrier not in carriers:
            label = row["UNIQUE_CARRIER_NAME"]
            if labels.setdefault(carrier, label) != label:
                raise ValueError(f"Ambiguous reporting carrier {carrier}")
        code, body, family = equipment(row["AIRCRAFT_TYPE"])
        key = (origin, dest, carrier, code, body, family)
        totals[key][0] += departures
        if row["DATA_SOURCE"] in ("DU", "IU"):
            totals[key][1] += integer(row["DEPARTURES_SCHEDULED"])
        counts["passenger_rows"] += 1
        counts["departures"] += departures
        counts[
            "international" if row["DATA_SOURCE"].startswith("I") else "domestic"
        ] += departures
    if not totals:
        raise ValueError("No matching monthly passenger records")
    by_pair = defaultdict(list)
    for (origin, dest, airline, code, body, family), (dep, reported) in sorted(
        totals.items()
    ):
        entry = {"airline": airline, "type": code, "body": body, "departures": dep}
        if family:
            entry["family"] = family
        if reported:
            entry["scheduled"] = reported
        by_pair[origin, dest].append(entry)
    counts["pairs"] = len(by_pair)
    counts["groups"] = len(totals)
    routes = [
        {"from": a, "to": b, "operators": services}
        for (a, b), services in by_pair.items()
    ]
    data = {
        "month": month,
        "source": SOURCE,
        "title": "US DOT · BTS T-100 Segment (All Carriers)",
        "carrierLabels": dict(sorted(labels.items())),
        "routes": routes,
    }
    return data, dict(counts)


def build(source: bytes, month: str):
    airports = json.loads((ROOT / "data/network/network.json").read_bytes())["airports"]
    network = {code: set(item["destinations"]) for code, item in airports.items()}
    carriers = {
        item[k]
        for item in json.loads((ROOT / "public/data/carriers.json").read_bytes())
        for k in ("iata", "icao")
    }
    rows = csv.DictReader(io.StringIO(source.decode("utf-8"), newline=""))
    if tuple(rows.fieldnames or ()) != COLUMNS:
        raise ValueError("Column order changed")
    return summarize(rows, month, network, carriers)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--month", default=MONTH, metavar="YYYY-MM")
    ap.add_argument("--output", type=Path, default=OUTPUT, help="Destination folder")
    ap.add_argument(
        "--check",
        action="store_true",
        help="Verify the frozen snapshot without writing",
    )
    optional = ap.add_mutually_exclusive_group()
    optional.add_argument(
        "--download", action="store_true", help="Request the public official file"
    )
    optional.add_argument("--zip", type=Path, help="Use a TranStats full monthly ZIP")
    args = ap.parse_args()
    date.fromisoformat(args.month + "-01")
    folder = args.output
    archive = folder / f"t100-{args.month}.csv.gz"
    digest = folder / "snapshot.json"
    output = folder / "month.json"
    fetched = args.download or args.zip
    if fetched:
        source = project(
            download(args.month) if args.download else args.zip.read_bytes()
        )
    else:
        source = gzip.decompress(archive.read_bytes())
    data, stats = build(source, args.month)
    stamp = {
        "month": args.month,
        "source": SOURCE,
        "table": TABLE,
        "sha256Uncompressed": hashlib.sha256(source).hexdigest(),
        "counts": stats,
    }
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.check:
        if (
            json.loads(digest.read_bytes()) != stamp
            or output.read_text(encoding="utf-8") != text
        ):
            raise ValueError(
                "T-100 build differs from the frozen snapshot or mapped data"
            )
    else:
        folder.mkdir(exist_ok=True, parents=True)
        if fetched:
            archive.write_bytes(gzip.compress(source, compresslevel=9, mtime=0))
        elif (
            json.loads(digest.read_bytes())["sha256Uncompressed"]
            != stamp["sha256Uncompressed"]
        ):
            raise ValueError("Frozen source digest mismatch")
        digest.write_text(
            json.dumps(stamp, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(stamp, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
