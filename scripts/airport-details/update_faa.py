"""Refresh U.S. runway-end ILS facts from matching public FAA publications.

Run after building the airport catalogue. No external packages are required.
See docs/airport-details.md before changing the cycle.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public" / "data"
FAA = "https://www.faa.gov/air_traffic/flight_info/aeronav"
NASR = "https://nfdc.faa.gov/webContent/28DaySub/extra"
EFFECTIVE = "2026-11-26"
CYCLE = "2612"
VERIFIED = "2026-12-18"
INPUTS = {
    "apt.zip": (
        f"{NASR}/26_Nov_2026_APT_CSV.zip",
        "eef99c93e896073f2f8634232346de44ff833cc0a5113ca89cae15daab5a854b",
    ),
    "ils.zip": (
        f"{NASR}/26_Nov_2026_ILS_CSV.zip",
        "467dea3d566a4095450df1d2063cbbd50dc4ad9ff825c160779cfd1c126bd7e0",
    ),
    "dtpp.xml": (
        f"https://aeronav.faa.gov/d-tpp/{CYCLE}/xml_data/d-TPP_Metafile.xml",
        "0f0f97a668b19826d8f69f4bb88996455f51f0d0682534823168fbffa2793d61",
    ),
}


def verified_file(cache: Path, name: str) -> Path:
    url, expected = INPUTS[name]
    target = cache / name
    if target.exists():
        data = target.read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {target}. Review {url} before updating.")
    if not target.exists():
        target.write_bytes(data)
    return target


def rows(archive: ZipFile, name: str):
    with archive.open(f"{name}.csv") as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, encoding="latin-1")):
            if row["EFF_DATE"].replace("/", "-") != EFFECTIVE:
                raise ValueError(f"Wrong effective date in {name}")
            yield row


def published_ils(xml: Path) -> set[tuple[str, str]]:
    """Only include an ILS if its own runway end has an ILS chart this cycle."""
    root = ET.parse(xml).getroot()
    if root.get("cycle") != CYCLE:
        raise ValueError("d-TPP cycle mismatch")
    pairs = set()
    for airport in root.iter("airport_name"):
        for record in airport.findall("record"):
            title = record.findtext("chart_name", "")
            if record.findtext("chart_code") != "IAP" or not title.startswith("ILS "):
                continue
            match = re.search(r"\bRWY (\d{2}[LCR]?)\b", title)
            if match:
                pairs.add((airport.get("icao_ident"), match[1]))
    return pairs


def faa_facts(airports: list[dict], cache: Path) -> dict:
    catalogue = {a["icao"]: a for a in airports if a["icao"]}
    charts = published_ils(verified_file(cache, "dtpp.xml"))
    with ZipFile(verified_file(cache, "apt.zip")) as z:
        sites = {a["SITE_NO"]: a for a in rows(z, "APT_BASE") if a["ICAO_ID"] in catalogue}

    result = {}
    with ZipFile(verified_file(cache, "ils.zip")) as z:
        glide_slopes = {
            (a["SITE_NO"], a["RWY_END_ID"], a["ILS_LOC_ID"])
            for a in rows(z, "ILS_GS")
            if a["COMPONENT_STATUS"].startswith("OPERATIONAL")
        }
        for row in rows(z, "ILS_BASE"):
            site, end = row["SITE_NO"], row["RWY_END_ID"]
            if site not in sites or (site, end, row["ILS_LOC_ID"]) not in glide_slopes:
                continue
            if row["SYSTEM_TYPE_CODE"] not in {"LD", "LS", "LG"}:
                continue  # Exclude standalone localizers, LDA and SDF facilities.
            if not row["COMPONENT_STATUS"].startswith("OPERATIONAL"):
                continue
            if not re.fullmatch(r"I|II|III[ABC]?", row["CATEGORY"]):
                continue
            icao = sites[site]["ICAO_ID"]
            if (icao, end) not in charts:
                continue
            airport = catalogue[icao]
            if not any(end in r["ends"].split("/") for r in airport["runways"]):
                print(f"Skipped unmatched runway {icao} {end}")
                continue
            # FAA location identifiers and IATA codes are not interchangeable.
            iata = airport["iata"]
            record = result.setdefault(iata, {
                "approaches": [],
                "sources": [
                    {"title": f"FAA NASR · ILS · {EFFECTIVE}",
                     "url": f"{FAA}/aero_data/NASR_Subscription/{EFFECTIVE}/"},
                    {"title": f"FAA d-TPP · {icao} · {CYCLE}",
                     "url": f"{FAA}/digital_products/dtpp/search/results/"
                            f"?cycle={CYCLE}&ident={row['ARPT_ID']}"},
                ],
                "verified": VERIFIED,
            })
            if any(a["end"] == end for a in record["approaches"]):
                raise ValueError(f"Ambiguous glide path for {icao} {end}")
            record["approaches"].append({"end": end, "category": "CAT " + row["CATEGORY"]})

    for entry in result.values():
        entry["approaches"].sort(key=lambda a: a["end"])
    return result


def merge(existing: dict, generated: dict) -> dict:
    """Replace only FAA ILS fields. Preserve independently verified attributes."""
    result = {}
    for iata in sorted(existing.keys() | generated.keys()):
        previous = existing.get(iata, {}).copy()
        previous_sources = previous.pop("sources", [])
        verified = previous.pop("verified", VERIFIED)
        extra_sources = [
            s for s in previous_sources
            if not s["title"].startswith(("FAA NASR · ILS", "FAA d-TPP ·"))
        ]
        if len(extra_sources) != len(previous_sources):
            previous.pop("approaches", None)
        elif iata in generated and "approaches" in previous:
            raise ValueError(f"Review manually sourced ILS data for {iata}")
        if previous and not extra_sources:
            raise ValueError(f"Missing sources for non-FAA facts at {iata}")
        if iata in generated:
            record = generated[iata]
            # Keep the earliest verification date for independently reviewed facts.
            result[iata] = {
                **previous,
                **record,
                "sources": record["sources"] + extra_sources,
                "verified": min(record["verified"], verified) if extra_sources else record["verified"],
            }
        elif previous:
            result[iata] = {**previous, "sources": extra_sources, "verified": verified}
    return result


def validate(airports: list[dict], records: dict) -> None:
    """Check manually edited facts and catalogue references without a network call."""
    catalogue = {a["iata"]: a for a in airports}
    if not records:
        raise ValueError("Empty airport details")
    for iata, record in records.items():
        if iata not in catalogue or not re.fullmatch("[A-Z]{3}", iata):
            raise ValueError(f"Unknown IATA code {iata}")
        if not record.get("sources") or not record.get("verified"):
            raise ValueError(f"Missing provenance for {iata}")
        date.fromisoformat(record["verified"])
        for source in record["sources"]:
            url = urlsplit(source["url"])
            if not source["title"].strip() or url.scheme != "https" or not url.hostname:
                raise ValueError(f"Invalid source for {iata}")
        if "grade" in record and "reportedGrade" in record:
            raise ValueError(f"Choose a single reference code evidence level for {iata}")
        for field in ("grade", "reportedGrade"):
            if field in record and not re.fullmatch("[1-4][A-F]", record[field]):
                raise ValueError(f"Invalid reference code for {iata}")
        if "reportedGrade" in record and not any(s.get("quality") == "secondary" for s in record["sources"]):
            raise ValueError(f"Missing secondary source for {iata}")
        runway_ids = {r["ends"] for r in catalogue[iata]["runways"] if r["ends"]}
        listed = set()
        for reference in record.get("runwayReferences", []):
            pair = reference["ends"]
            if pair not in runway_ids or pair in listed:
                raise ValueError(f"Duplicate or unknown runway pair {iata} {pair}")
            if not re.fullmatch("[1-4][A-F]", reference["grade"]):
                raise ValueError(f"Invalid reference code for {iata} {pair}")
            listed.add(pair)
        if bool(record.get("note")) != bool(record.get("noteZh")):
            raise ValueError(f"Missing note translation for {iata}")
        if "maxAircraft" in record and "witnessedAircraft" in record:
            raise ValueError(f"Choose a single aircraft evidence level for {iata}")
        for field in ("maxAircraft", "witnessedAircraft"):
            if field in record and not re.fullmatch("[A-Z0-9]{2,4}", record[field]):
                raise ValueError(f"Invalid aircraft type for {iata}")
        ends = {e for pair in runway_ids for e in pair.split("/")}
        seen = set()
        for approach in record.get("approaches", []):
            end = approach["end"]
            if end in seen or (end != "*" and (not end or end not in ends)):
                raise ValueError(f"Duplicate or unknown runway end {iata} {end}")
            if not re.fullmatch("CAT (I|II|III[ABC]?)", approach["category"]):
                raise ValueError(f"Invalid category for {iata} {end}")
            seen.add(end)
        if not seen and not (record.keys() & {"grade", "reportedGrade", "maxAircraft", "witnessedAircraft"}):
            raise ValueError(f"No facts for {iata}")


def serialize(records: dict) -> str:
    # One complete airport per line keeps changes easy to inspect in Git.
    lines = [f'  "{key}": ' + json.dumps(value, ensure_ascii=False, separators=(",", ":"))
             for key, value in sorted(records.items())]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--airports", type=Path, default=PUBLIC / "airports.json")
    parser.add_argument("--output", type=Path, default=PUBLIC / "airport-details.json")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache" / "airport-details" / CYCLE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Rebuild FAA records in memory and compare.")
    mode.add_argument("--validate-only", action="store_true", help="Check the local files offline.")
    args = parser.parse_args()
    airports = json.loads(args.airports.read_text(encoding="utf-8"))
    current = json.loads(args.output.read_text(encoding="utf-8"))
    if args.validate_only:
        validate(airports, current)
        print(f"Validated {len(current)} airport records")
        return
    args.cache.mkdir(parents=True, exist_ok=True)
    generated = faa_facts(airports, args.cache)
    if not generated:
        raise ValueError("No FAA procedures matched the airport catalogue")
    records = merge(current, generated)
    validate(airports, records)
    if args.check:
        if records != current:
            raise SystemExit("FAA facts differ from the checked-in data")
    else:
        args.output.write_bytes(serialize(records).encode("utf-8"))
    print(f"{len(generated)} FAA airports, {sum(len(a['approaches']) for a in generated.values())} runway ends")


if __name__ == "__main__":
    main()
