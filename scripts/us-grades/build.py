"""Rebuild FAA classifications from pinned public sources, or replay the small fact table."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = HERE / "faa.csv"
OUTPUT = ROOT / "public/data/grades-us.json"
FACILITIES = ROOT / "public/data/airports.json"
AIRPORT_ARCHIVE = json.loads((ROOT / "scripts/airports/sources.json").read_bytes())[
    "faa_airports.zip"
]
FILES = {
    "passenger.xlsx": (
        "https://www.faa.gov/airports/planning_capacity/passenger_allcargo_stats/passenger/arp-cy2025-all-enplanements.xlsx",
        "c4496b4071316b60585fe43a93a0ab05c55f71416c7c707cceb19e636e28fb35",
    ),
    "cert.xlsx": (
        "https://www.faa.gov/sites/faa.gov/files/arp-aas-part139-cert-status-table-2026-09-03.xlsx",
        "808d7bc817e8b50881e2e61773aacfad8a0f675774f8bd94d2bc77f402147fc7",
    ),
    "faa_airports.zip": (AIRPORT_ARCHIVE["url"], AIRPORT_ARCHIVE["sha256"]),
}
HUB = {"L": "Large", "M": "Medium", "S": "Small", "N": "Nonhub Primary"}
MARKETS = {"US", "AS", "GU", "MP", "PR", "VI"}
COLUMNS = ["lid", "icao", "lat", "lon", "hub", "class", "arff"]
AL = "https://www.aldot.gov/publications/Aero/pdf/aldotsystemplantechnicalreport.pdf"
OK = "https://oklahoma.gov/content/dam/ok/en/oac/documents/airports-airport-system-plan/OASP%20Technical%20Report%202024.pdf"
DESIGN = {
    # For state plans use the Actual column, not the objective.
    **{
        key: (code, 2021, "ALDOT · Alabama Statewide Airport System Plan", AL, page)
        for key, code, page in [
            ("BHM", "D-IV", 331),
            ("HSV", "D-IV", 332),
            ("DHN", "D-IV", 337),
            ("GUF", "C-III", 339),
            ("MGM", "D-V", 341),
            ("MOB", "D-V", 342),
            ("MSL", "C-III", 343),
        ]
    },
    **{
        key: (code, 2022, "OAC · Oklahoma 2021 Airport System Plan", OK, page)
        for key, code, page in [
            ("LAW", "D-IV", 365),
            ("SWO", "C-III", 374),
            ("TUL", "D-IV", 377),
            ("OKC", "D-IV", 385),
        ]
    },
    "SAN": (
        "D-V",
        2026,
        "San Diego · Airport layout plan",
        "https://www.san.org/wp-content/uploads/2026/10/02-03-Data-Sheets.pdf",
        1,
    ),
    "DLH": (
        "D-V",
        2025,
        "Duluth · Airport data sheet",
        "https://duluthairport.com/wp-content/uploads/2025/08/DLH-Sheet-02_Airport-Data-Sheet_-June-10-2025.pdf",
        1,
    ),
    "LAX": (
        "D-V",
        2015,
        "LAWA · Part 150 Noise Exposure Map · Ch. 3",
        "https://www.lawa.org/sites/lawa/files/documents/14CFRPart150_FinalNEMReport_LAX-CH3.pdf",
        1,
    ),
    "SFO": (
        "D-V",
        2016,
        "SFO · Airport Development Plan · Ch. 3",
        "https://www.flysfo.com/sites/default/files/default/about/Chapter_3_Inventory_Draft_Final.pdf",
        17,
    ),
}


def fetch(cache, name):
    url, digest = FILES[name]
    path = cache / name
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=45) as response:
            content = response.read()
    else:
        content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"Unexpected revision of {url}")
    if not path.exists():
        path.write_bytes(content)
    return io.BytesIO(content)


def sheet(file):
    with ZipFile(file) as workbook:
        texts = [
            "".join(c.itertext())
            for c in ET.fromstring(workbook.read("xl/sharedStrings.xml"))
        ]
        grid = ET.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
        for row in grid.findall(".//{*}row"):
            data = {}
            for cell in row.findall("{*}c"):
                value = cell.findtext("{*}v")
                if value:
                    col = cell.attrib["r"][0]
                    data[col] = (
                        texts[int(value)] if cell.get("t") == "s" else value
                    ).strip()
            yield data


def extract(cache):
    passenger = list(sheet(fetch(cache, "passenger.xlsx")))
    certified = list(sheet(fetch(cache, "cert.xlsx")))
    assert passenger[0]["D"] == "Locid" and passenger[0]["H"] == "Hub"
    assert certified[6]["I"] == "Class" and certified[6]["J"] == "ARFF Index"
    hubs = {r["D"]: HUB[r["H"]] for r in passenger if r.get("G") == "P"}
    active = {
        r["C"]: (r["I"], r["J"])
        for r in certified
        if not r.get("F") and r.get("C") and r.get("I") in {"I", "II", "III", "IV"}
    }
    assert len(hubs) == 402 and len(active) == 505
    result = []
    with ZipFile(fetch(cache, "faa_airports.zip")) as archive:
        for row in csv.DictReader(
            io.TextIOWrapper(archive.open("APT_BASE.csv"), encoding="latin1")
        ):
            lid = row["ARPT_ID"]
            if not row["ICAO_ID"] or row["ARPT_STATUS"] != "O":
                continue
            cls, fire = active.get(lid, ("", ""))
            # Omit any discrepant values and inactive operating certificates.
            if cls and row["FAR_139_TYPE_CODE"] != f"{cls} {fire}":
                cls, fire = "", ""
            if lid in hubs or cls:
                result.append(
                    [
                        lid,
                        row["ICAO_ID"],
                        row["LAT_DECIMAL"],
                        row["LONG_DECIMAL"],
                        hubs.get(lid, ""),
                        cls,
                        fire,
                    ]
                )
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(sorted(result))
    return out.getvalue()


def build(raw):
    data = list(csv.DictReader(io.StringIO(raw)))
    index = {r["icao"]: r for r in data}
    assert len(index) == len(data)
    result = {}
    for airport in json.loads(FACILITIES.read_bytes()):
        if airport["country"] not in MARKETS or airport["icao"] not in index:
            continue
        row = index[airport["icao"]]
        lat = airport["lat"]
        d = math.hypot(
            float(row["lat"]) - lat,
            (float(row["lon"]) - airport["lon"]) * math.cos(math.radians(lat)),
        )
        if d * 111.32 > 5:
            continue
        details = {"verified": "2026-12-18", "sources": []}
        if airport["iata"] in DESIGN:
            code, year, title, url, page = DESIGN[airport["iata"]]
            details.update(system="FAA ARC", reference=code, referenceYear=year)
            details["sources"].append(
                {"title": f"{title} · {year} · p. {page}", "url": f"{url}#page={page}"}
            )
            details["sources"].append(
                {
                    "title": "FAA · U.S. AIP GEN 1.7 · Annex 14",
                    "url": "https://www.faa.gov/air_traffic/publications/atpubs/aip_html/part1_gen_section_1.7.html",
                }
            )
        if row["hub"]:
            assert row["hub"] in HUB.values()
            details["hub"] = row["hub"]
            details["sources"].append(
                {
                    "title": "FAA · CY 2025 enplanements",
                    "url": FILES["passenger.xlsx"][0],
                }
            )
        if row["class"]:
            assert row["class"] in {"I", "II", "III", "IV"} and re.fullmatch(
                "[A-E]", row["arff"]
            )
            details["certification"] = row["class"]
            details["arff"] = row["arff"]
            details["sources"].extend(
                [
                    {
                        "title": "FAA · Part 139 · 2026-09-03",
                        "url": FILES["cert.xlsx"][0],
                    },
                    {
                        "title": "FAA · NASR APT · 2026-11-26",
                        "url": FILES["faa_airports.zip"][0],
                    },
                ]
            )
        result[airport["iata"]] = details
    for code in ("LAX", "JFK", "ORD", "SFO", "DFW"):
        assert (
            result[code]["hub"],
            result[code]["certification"],
            result[code]["arff"],
        ) == ("Large", "I", "E")
    assert set(DESIGN) <= result.keys(), set(DESIGN) - result.keys()
    return dict(sorted(result.items()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--cache", type=Path, default=ROOT / ".work/us-grades")
    args = p.parse_args()
    raw = extract(args.cache) if args.refresh else SOURCE.read_text(encoding="utf8")
    data = build(raw)
    if args.check:
        assert SOURCE.read_text(encoding="utf8") == raw
        assert json.loads(OUTPUT.read_bytes()) == data
    else:
        if args.refresh:
            SOURCE.write_text(raw, encoding="utf8", newline="\n")
        OUTPUT.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf8",
            newline="\n",
        )
    print(
        len(data),
        "airports",
        sum("hub" in r for r in data.values()),
        "hub classifications",
        sum("certification" in r for r in data.values()),
        "certificate and ARFF records",
    )


if __name__ == "__main__":
    main()
