"""Generate the US design-code supplement from the dated public evidence register.

The register is deliberately scoped by airport, runway or runway end. No class
is inferred from a flight, runway length or availability of other FAA fields.
"""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "public/data/grades-us-extra.json"
# Each source carries its publication date. The page refers to the PDF index.
SOURCES = {
    "ase": (
        2014,
        "Aspen/Pitkin County · Regulatory research · Appendix A-3",
        "https://www.aspenairport.com/wp-content/uploads/2020/09/ASE-Future-Air-Service-Planning-Study-Phase-II-Final-Report-Updated-7_7_14_0-1.pdf",
        137,
    ),
    "ga": (
        2022,
        "Georgia DOT · Statewide Air Cargo Study · Table 7-4",
        "https://www.dot.ga.gov/InvestSmart/Aviation/Documents/AirCargo/TechnicalReport_AirCargoStudy.pdf",
        195,
    ),
    "phx": (
        2006,
        "FAA · Phoenix Sky Harbor · Record of Decision",
        "https://www.faa.gov/sites/faa.gov/files/airports/environmental/environmental_documents/phx/rod_phoenix.pdf",
        20,
    ),
    "tx": (
        2011,
        "H-GAC · Regional Aviation System Plan · Table 4",
        "https://www.h-gac.com/getmedia/c5b3a07c-4da6-4122-ae5f-d33f3516dd76/Regional%20Aviation%20System%20Plan.pdf",
        33,
    ),
    "nj": (
        2022,
        "NJDOT · State Airport System Plan · Appendix C, table 3",
        "https://www.nj.gov/transportation/freight/aviation/documents/SASP_FinalTechnicalReport.pdf",
        284,
    ),
    "bos": (
        2021,
        "Massport · BOS runway safety project · Airport Layout Plan review",
        "https://www.massport.com/sites/default/files/2023-10/9-27-enf_compiled_final_083021.pdf",
        186,
    ),
    "bos-rdc": (
        2025,
        "Massport · Environmental data report · Project mitigation",
        "https://www.massport.com/sites/default/files/2025-10/10_Project-Mitigation.pdf",
        18,
    ),
    "bna-rdc": (
        2021,
        "MNAA · Airport Layout Plan · Runway Data Table",
        "https://flynashville.com/wp-content/uploads/2022/11/PL-SH001-DATA.pdf",
        1,
    ),
    "md": (
        2023,
        "Maryland DOT · Maryland Aviation System Plan · Table 3-4",
        "https://marylandregionalaviation.aero/wp-content/uploads/2023/04/2023-MASP-Technical-Report.pdf",
        104,
    ),
    "mia": (
        2015,
        "Miami-Dade Aviation Department · Airport Layout Plans Set Narrative Report",
        "https://www.miami-airport.com/library/pdfdoc/HB_915/MIA%20ALP%20Narrative_Final.pdf",
        24,
    ),
    "bna": (
        2014,
        "MNAA · Master Plan Update · §1.1.1",
        "https://flynashville.com/wp-content/uploads/2020/02/BNA-MPU-INVENTORY-OF-EXISTING-FACILITIES-AND-CONDITIONS.pdf",
        6,
    ),
    "nv": (
        2004,
        "Nevada DOT · Nevada Airport System Plan · Table 5-1",
        "https://epubs.nsla.nv.gov/statepubs/epubs/31428003030067.pdf",
        175,
    ),
    "fl": (
        2010,
        "FASP · Orlando International Airport · Existing facilities",
        "https://www.cfaspp.com/FASP/AirportPDFs/orlando_intl_%28mar2010%29.pdf",
        2,
    ),
    "slc": (
        2020,
        "Salt Lake City · Facility requirements · §3.2.1.2",
        "https://slcairport.com/assets/pdfDocuments/Master-Plan/Facility-Requirements-June-3-2020.pdf",
        20,
    ),
    "tpa": (
        2024,
        "Tampa International · Master Plan Update · Table 2.2-2",
        "https://www.tampaairport.com/sites/default/files/2025-04/Volume%201%20Chapters%201-4.pdf",
        30,
    ),
    "msp": (
        2023,
        "Metropolitan Airports Commission · MSP 2040 LTP · §3.3.1, Table 3-35",
        "https://www.mspairport.com/sites/default/files/2023-10/2040%20LTP%20Document_Ch-3_Facility%20Requirements_FINAL.pdf",
        32,
    ),
    "tasp": (
        2010,
        "TxDOT · Texas Airport System Plan · Current Design Standard",
        "https://ftp.txdot.gov/pub/txdot-info/avn/tasp_2010.pdf",
        87,
    ),
    "ord": (
        2020,
        "Chicago Department of Aviation · 09C/27C · Q7",
        "https://www.flychicago.com/SiteCollectionDocuments/Community/Noise/OHare/FAQNewRunway9C-27CFINAL9.9.20.pdf",
        2,
    ),
    "fll": (
        2017,
        "Broward County · Airport Layout Plan · Existing runway data",
        "https://cragenda.broward.org/docs/2017/CCCM/20170606_541/24632_ALP%20Update%20May%202017.pdf",
        2,
    ),
    "anc": (
        2025,
        "Alaska DOT&PF · ANC Airport Layout Plan · Existing runway data",
        "https://dot.alaska.gov/stwdav/documents/ALP/AnchorageAirportALP.pdf",
        2,
    ),
}
ARC = {
    **{
        iata: ("D-V", "ase")
        for iata in ["ORD", "DEN", "DTW", "JFK", "SEA", "CVG", "BQN", "TOL"]
    },
    "ATL": ("D-V", "ga"),
    "ABY": ("D-IV", "ga"),
    "SAV": ("D-IV", "ga"),
    "CSG": ("C-III", "ga"),
    "AGS": ("D-III", "ga"),
    "BQK": ("D-IV", "ga"),
    "MCN": ("D-III", "ga", 196),
    "BNA": ("D-V", "bna"),
    "BOS": ("D-V", "bos"),
    "PHX": ("D-V", "phx"),
    "IAH": ("D-V", "tx"),
    "HOU": ("C-IV", "tx"),
    "MIA": ("D-VI", "mia"),
    "EWR": ("D-V", "nj"),
    "TTN": ("C-III", "nj"),
    "BWI": ("D-V", "md"),
    "HGR": ("C-III", "md"),
    "SBY": ("C-III", "md"),
    "LAS": ("D-V", "nv"),
    "RNO": ("D-V", "nv", 176),
    "EKO": ("C-III", "nv"),
    "MSP": ("D-V", "msp"),
    # TxDOT defines its Current Design Standard as FAA approach category
    # and wingspan group (p. 87). Do not substitute a forecast airport role.
    **{
        iata: (code, "tasp", page)
        for page, code, iatas in [
            (88, "C-IV", "ABI BPT"),
            (88, "D-IV", "AMA"),
            (88, "D-V", "AUS"),
            (89, "D-IV", "BRO CLL"),
            (90, "D-IV", "CRP DAL DFW"),
            (91, "D-V", "ELP"),
            (91, "D-IV", "GRK"),
            (92, "D-V", "HRL"),
            (93, "D-IV", "LRD GGG LBB"),
            (94, "D-IV", "MFE MAF"),
            (96, "C-IV", "SJT"),
            (96, "D-V", "SAT"),
            (97, "D-IV", "TXK VCT ACT"),
            (97, "C-III", "TYR"),
            (97, "D-VI", "SPS"),
        ]
        for iata in iatas.split()
    },
}
# Publish design-group-only records as such. Leave the approach category blank.
ADG = {"MCO": ("VI", "fl")}
NOTES = {
    "CLT": (
        "2022 年报告显示，ADG V 飞机在 C 廊以南滑行时须按单通道运行。第四跑道的建设标准未计入现状。",
        "The 2022 assessment requires single-lane use by ADG V aircraft south of Concourse C. The proposed fourth runway is excluded.",
    ),
    "LGA": (
        "ADG IV 仅指 2017 年报告中旧 C、D 航站区的少数机位。改建后的能力需另行核实。",
        "ADG IV applies to a few stands at the former Terminals C and D in 2017. Post-redevelopment capability is unverified.",
    ),
    "DCA": (
        "2025 年资料中的 ADG IV 仅适用于主跑道 01/19，其他两条跑道主要供较小飞机使用。",
        "The 2025 ADG IV figure applies only to the primary runway 01/19. The two other runways mainly serve smaller aircraft.",
    ),
    "IAD": (
        "2025 年资料显示机场可保障 ADG VI 飞机，须遵循 FAA 批准的特定运行程序和滑行路线。",
        "In 2025, MWAA reported ADG VI capability subject to FAA-approved operating procedures and taxi routes.",
    ),
    "PHL": (
        "费城市 2025 年报告确认机场可保障 ADG VI 飞机，未逐条确认所有跑道及机位。",
        "The 2025 city report confirms ADG VI capability for the airfield. Individual runways and stands are not specified.",
    ),
    "MIA": (
        "2015 年规划的机场级 ARC 与各跑道端设计标准不同。A380 在 08R/26L 和 09/27 运行有限制。",
        "The 2015 airport ARC differs from individual runway design codes. A380 operations on 08R/26L and 09/27 are subject to restrictions.",
    ),
    "ORD": (
        "2014 年资料中的机场级代码早于 09C/27C 跑道。2020 年该跑道单独公布为 ADG VI。",
        "The 2014 airport code predates runway 09C/27C. In 2020 the city separately identified this runway as ADG VI.",
    ),
    "MCO": (
        "2010 年资料仅列设计组 VI，未公布完整的 FAA ARC。",
        "The 2010 source gives design group VI only, without a complete FAA ARC.",
    ),
}
CAPABILITIES = {
    "CLT": (
        "V",
        2022,
        "CLT · Capacity EA · Ch. 1, p. 16 · single-lane restriction south of Concourse C",
        "https://www.airportprojects.net/clt-capacity-ea/wp-content/uploads/sites/38/2022/03/Final-EA-Chapter-1-Purpose-and-Need.pdf#page=16",
    ),
    "DCA": (
        "IV",
        2025,
        "MWAA · 2025A Official Statement · Primary runway 01/19 only · p. 153",
        "https://www.mwaa.com/sites/mwaa.com/files/2025-06/2025A%20AVI%20Final%20Official%20Statement.pdf#page=153",
    ),
    "IAD": (
        "VI",
        2025,
        "MWAA · Dulles RFI · FAA-approved routes and operating procedures apply",
        "https://www.mwaa.com/iad-rfi",
    ),
    "LGA": (
        "IV",
        2017,
        "Port Authority · East Side EA · Terminals C and D, limited stands only",
        "https://corpinfo.panynj.gov/content/dam/port-authority/about/studies-and-reports-pdfs/EA-Delta%20Reconfig_LGA_May2017-with-FONSI-ROD.pdf#page=45",
    ),
    "PHL": (
        "VI",
        2025,
        "City of Philadelphia · §2.1.1 · Airfield · p. 99",
        "https://www.phl.org/drupalbin/media/airportrevenuerefundingbondsseries2025a-bweb_compressed_0.pdf#page=99",
    ),
}
# Existing runway and direction-specific codes only. Older sources sometimes
# publish just the AAC and ADG. The visibility component then stays absent.
RDC = {
    "FLL": ("fll", {"10L/28R": "D-V-4000", "10R/28L": "D-V-4000"}),
    "ANC": (
        "anc",
        {
            "07R": "D-VI-1200",
            "25L": "D-VI-VIS",
            "07L": "D-V-1200",
            "25R": "D-V-VIS",
            "15": "D-V-4000",
            "33": "D-V-5000",
        },
    ),
    "BNA": (
        "bna-rdc",
        {
            "02L": "D-V-1200",
            "20R": "D-V-4000",
            "02C": "D-IV-2400",
            "20C": "D-IV-5000",
            "02R": "D-V-1200",
            "20L": "D-IV-2400",
            "13": "D-V-5000",
            "31": "D-V-4000",
        },
    ),
    "MIA": (
        "mia",
        {
            "08L": "D-V-5000",
            "26R": "D-V-4000",
            "08R": "D-V-2400",
            "26L": "D-V-4000",
            "09": "D-V-2400",
            "27": "D-V-2400",
            "12": "D-V-4000",
            "30": "D-V-4000",
        },
        25,
    ),
    "BOS": ("bos-rdc", {"09/27": "D-V"}),
    "SLC": (
        "slc",
        {"16R/34L": "D-V", "16L/34R": "D-V", "17/35": "D-IV", "14/32": "B-II"},
    ),
    "MSP": (
        "msp",
        {"04/22": "D-V", "12L/30R": "D-V", "12R/30L": "D-V", "17/35": "D-V"},
    ),
    "TPA": (
        "tpa",
        {
            "01L": "D-V-1200",
            "19R": "D-V-2400",
            "01R": "D-V-4000",
            "19L": "D-V-1200",
            "10": "D-IV-5000",
            "28": "D-IV-5000",
        },
    ),
}


def reference(record, system, code, source, page=None):
    year, title, url, first = SOURCES[source]
    page = page or first
    link = {"title": f"{title} · {year} · p. {page}", "url": f"{url}#page={page}"}
    if link not in record["sources"]:
        record["sources"].append(link)
    return {"system": system, "reference": code, "referenceYear": year}


def build():
    sites = {
        a["iata"]: a
        for a in json.loads((ROOT / "public/data/airports.json").read_bytes())
    }
    base = json.loads((ROOT / "public/data/grades-us.json").read_bytes())
    result = {}
    if set(ARC) & set(ADG):
        raise ValueError("Use the full airport reference where reported.")
    for key in sorted(set(ARC) | set(ADG) | set(RDC) | set(CAPABILITIES)):
        if key not in sites or sites[key]["country"] not in {
            "US",
            "PR",
            "GU",
            "AS",
            "MP",
            "VI",
        }:
            raise ValueError(f"Unknown US airport {key}")
        if base.get(key, {}).get("reference"):
            raise ValueError(f"Overlapping airport-level records for {key}")
        row = {"verified": "2026-12-18", "sources": []}
        if key in CAPABILITIES:
            group, year, title, url = CAPABILITIES[key]
            row.update(capabilityGroup=group, capabilityYear=year)
            row["sources"].append({"title": f"{title} · {year}", "url": url})
            if key == "CLT":
                row["sources"].append(
                    {
                        "title": "CLT · Appendix B · Fleet mix · 2021 · Table 2-3",
                        "url": "https://www.airportprojects.net/clt-capacity-ea/wp-content/uploads/sites/38/2021/10/Appendix-B-Purpose-and-Need-and-Alternatives-RDEA.pdf#page=174",
                    }
                )
            if key == "IAD":
                row["sources"].append(
                    {
                        "title": "MWAA · 2025A Official Statement · p. 156",
                        "url": "https://www.mwaa.com/sites/mwaa.com/files/2025-06/2025A%20AVI%20Final%20Official%20Statement.pdf#page=156",
                    }
                )
                row["sources"].append(
                    {
                        "title": "US DOT · RFI · 2025-12-05",
                        "url": "https://www.govinfo.gov/content/pkg/FR-2025-12-05/pdf/2025-22010.pdf",
                    }
                )
        if key in ARC:
            if not re.fullmatch(r"[A-E]-(I|II|III|IV|V|VI)", ARC[key][0]):
                raise ValueError(f"Invalid ARC for {key}")
            row.update(reference(row, "FAA ARC", *ARC[key]))
        if key in ADG:
            if not re.fullmatch(r"I|II|III|IV|V|VI", ADG[key][0]):
                raise ValueError(f"Invalid ADG for {key}")
            row.update(reference(row, "FAA ADG", *ADG[key]))
        if key == "ORD":
            if "09C/27C" not in {r["ends"] for r in sites[key]["runways"]}:
                raise ValueError("Check ORD 09C/27C against current airport data")
            row["runwayCodes"] = [
                {"ends": "09C/27C", **reference(row, "FAA ADG", "VI", "ord")}
            ]
        if key in RDC:
            source, runways, *page = RDC[key]
            actual = {a["ends"] for a in sites[key]["runways"]}
            endpoints = {x for r in actual for x in r.split("/")}
            row["runwayCodes"] = []
            for ends, code in runways.items():
                if ends not in actual | endpoints:
                    raise ValueError(f"Verify {key} runway {ends}")
                if not re.fullmatch(
                    r"[A-E]-(I|II|III|IV|V|VI)(-(1200|1600|1800|2400|4000|5000|VIS))?",
                    code,
                ):
                    raise ValueError(f"Invalid RDC: {key} runway {ends}")
                row["runwayCodes"].append(
                    {"ends": ends, **reference(row, "FAA RDC", code, source, *page)}
                )
        if not row["sources"]:
            raise ValueError(f"No source for {key}")
        if key in NOTES:
            row["noteZh"], row["note"] = NOTES[key]
        elif row.get("referenceYear", 9999) < 2016:
            year = row["referenceYear"]
            row["noteZh"] = (
                f"{year} 年设计资料，仅供历史参考。当前可保障机型可能已变更。"
            )
            row["note"] = (
                f"Historical design record from {year}. The aircraft supported today may differ."
            )
        if key in CAPABILITIES and not row.get("noteZh"):
            raise ValueError(f"Missing scope for {key}")
        result[key] = row
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build()
    if args.check:
        if json.loads(OUTPUT.read_bytes()) != data:
            raise ValueError("Stale FAA supplement")
    else:
        OUTPUT.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf8",
            newline="\n",
        )
    runway_count = sum(len(r.get("runwayCodes", [])) for r in data.values())
    print(
        f"{len(data)} sites, {len(ARC)} ARC, {len(ADG)} ADG only, {runway_count} runway codes."
    )
