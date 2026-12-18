"""Historical passenger samples ranked by the FAA's reference wingspan for each type."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
SPANS = Path(__file__).with_name("wingspan.csv")
OUTPUT = DATA / "observations/airport-aircraft.json"
URL = "https://www.faa.gov/airports/engineering/aircraft_char_database/aircraft_data"
DIGEST = "3e68848b6bb99f9700e25d33c080b993a80dc962d581a391f89aee94b6c8fcb3"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def reference(source):
    if sha256(source).hexdigest() != DIGEST:
        raise ValueError("The FAA source workbook changed. Check the headers, units and variants.")
    types = {
        r["type"]
        for feed in ("observations/weekly.csv", "us-ontime/historical.csv")
        for r in rows(DATA / feed)
        if r["type"]
    }
    spans = {}
    with ZipFile(BytesIO(source)) as book:
        shared = ["".join(s.itertext()) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
        for row in sheet.findall(".//{*}row"):
            values = {}
            for cell in row.findall("{*}c"):
                text = cell.findtext("{*}v")
                if not text:
                    continue
                col = cell.get("r").rstrip("0123456789")
                values[col] = shared[int(text)] if cell.get("t") == "s" else text
            if row.get("r") == "1":
                assert values["A"] == "ICAO_Code"
                assert all(values[k].startswith("Wingspan_ft_") for k in ("P", "Q"))
                continue
            code = values.get("A", "").strip()
            if code not in types:
                continue
            for key in ("P", "Q"):
                try:
                    feet = float(values[key])
                except (ValueError, KeyError):
                    continue
                if 10 <= feet < 265:
                    spans[code] = max(spans.get(code, 0), feet)
    if spans.get("A388") != 261.7 or spans.get("B77W") != 212.6:
        raise ValueError("Unexpected wingspan for reference aircraft")
    return spans


def summarize(spans):
    network = json.loads((DATA / "network/network.json").read_bytes())["airports"]
    markets = {(a, b) for a, record in network.items() for b in record["destinations"]}
    records = defaultdict(lambda: defaultdict(set))
    official = set()
    for src in ("us-ontime/historical.csv", "observations/weekly.csv"):
        dot = src.startswith("us-")
        for row in rows(DATA / src):
            a, b, typ = row["from"], row["to"], row["type"]
            if (a, b) not in markets or (not dot and (a, b) in official):
                continue
            if dot:
                official.add((a, b))
            if typ not in spans:
                continue
            for code in (a, b):
                records[code][typ].update(row["days"])
    result = {}
    for station, entries in sorted(records.items()):
        # A single departure date may be a diversion or receiver anomaly.
        eligible = [model for model, days in entries.items() if len(days) >= 2]
        if not eligible:
            continue
        model = max(eligible, key=lambda m: (spans[m], len(entries[m]), m))
        result[station] = {
            "type": model,
            "meters": round(spans[model] * 0.3048, 1),
            "days": len(entries[model]),
        }
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx", type=Path)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.xlsx or args.download:
        source = args.xlsx.read_bytes() if args.xlsx else urlopen(URL, timeout=30).read()
        wings = reference(source)
        if not args.check:
            with SPANS.open("w", encoding="utf8", newline="") as file:
                writer = csv.writer(file, lineterminator="\n")
                writer.writerow(["icao", "max_wingspan_ft"])
                writer.writerows(sorted(wings.items()))
    spans = {r["icao"]: float(r["max_wingspan_ft"]) for r in rows(SPANS)}
    if args.xlsx or args.download:
        assert spans == wings
    data = summarize(spans)
    if args.check:
        assert json.loads(OUTPUT.read_bytes()) == data
    else:
        OUTPUT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    print(f"{len(data)} airports, {len(spans)} reference types")


if __name__ == "__main__":
    main()
