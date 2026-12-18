"""Historical FAA C060 foreign-airport records. No inference about present authorization."""

from __future__ import annotations

import argparse
import json
import re
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/data/grades-foreign.json"
SOURCE = "https://www.faa.gov/sites/faa.gov/files/Foreign_SA-CAT-I_and_CAT-II-III-Pub_14.xlsx"
HASH = "bf808beb58fbb32aed1656736a32c0a05c93f78b193cf8a55456953ccf6d9a4a"
LANDING = "https://www.faa.gov/about/officeorg/headquartersoffices/avs/foreign-facilities-approved-sa-category-i-and-category"
NOTICE = "https://www.faa.gov/about/office_org/headquarters_offices/avs/offices/afx/afs/afs400/afs420/Guidance_for_Foreign_State_Instrument"
DOCS = [
    {"title": "FAA · C060 Foreign facilities · Pub 14 · 2025-06-06", "url": LANDING},
    {"title": "FAA · Foreign facility review discontinued · 2026-02-10", "url": NOTICE},
]


def extract(source):
    if sha256(source).hexdigest() != HASH:
        raise ValueError(
            "Unexpected source version. Check publication, field names, restrictions and dates."
        )
    sites = {
        x["icao"]: x for x in json.loads((ROOT / "public/data/airports.json").read_bytes()) if x["icao"]
    }
    result = {}
    with ZipFile(BytesIO(source)) as z:
        shared = ["".join(s.itertext()) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        for row in sheet.findall(".//{*}row"):
            c = {}
            for x in row.findall("{*}c"):
                if not (text := x.findtext("{*}v")):
                    continue
                c[x.get("r").rstrip("0123456789")] = shared[int(text)] if x.get("t") == "s" else text
            if c.get("B") == "ICAO":
                assert c["G"] == "Category II Runway" and c["H"] == "Category III Runway"
            a = sites.get(c.get("B"))
            # The regional supplement covers Canada. Exclude entries affected
            # by restrictions, work or renumbering in later publications.
            if not a or a["country"] == "CA" or a["iata"] in {"XIY", "KMG", "JNB"}:
                continue
            if c.get("I", "").strip() and a["iata"] != "FRA":
                continue
            ends = {e for line in a["runways"] for e in line["ends"].split("/")}
            categories = {}
            for key, category in (("G", "CAT II"), ("H", "CAT III")):
                for token in re.split("[,/]", c.get(key, "")):
                    # SA CAT II requires specific authorization. Do not merge.
                    match = re.fullmatch(r"(\d{1,2})([LCR]?)", token.strip().upper())
                    if match:
                        end = match[1].zfill(2) + match[2]
                        if end in ends:
                            categories[end] = category
            if categories:
                result[a["iata"]] = {
                    "archivedApproaches": [
                        {"end": k, "category": v} for k, v in sorted(categories.items())
                    ],
                    "sources": DOCS,
                    "verified": "2026-12-18",
                }
    return dict(sorted(result.items()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx", type=Path)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.xlsx or args.download:
        data = extract(args.xlsx.read_bytes() if args.xlsx else urlopen(SOURCE, timeout=30).read())
        if args.check:
            assert data == json.loads(OUT.read_bytes())
        else:
            OUT.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n"
            )
    else:
        data = json.loads(OUT.read_bytes())
    sites = {x["iata"]: x for x in json.loads((ROOT / "public/data/airports.json").read_bytes())}
    for code, item in data.items():
        ends = {end for r in sites[code]["runways"] for end in r["ends"].split("/")}
        assert item["sources"] == DOCS
        assert all(
            entry["end"] in ends and entry["category"] in ("CAT II", "CAT III")
            for entry in item["archivedApproaches"]
        )
    assert len(data["FRA"]["archivedApproaches"]) == 6
    print(
        len(data),
        "airports,",
        sum(len(v["archivedApproaches"]) for v in data.values()),
        "FAA archive ends",
    )


if __name__ == "__main__":
    main()
