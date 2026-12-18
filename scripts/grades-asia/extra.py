"""Compile and validate manually transcribed airport-specific official facts."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "public" / "data"
OUTPUT = BASE / "grades-asia-extra.json"
SG = ("https://aim-sg.caas.gov.sg/aim-content/uploads/aip/29-OCT-2026/"
      "AIP-1/2026-10-29-000000/pdf/")
AU = "https://www.airservicesaustralia.com/aip/current/"
APAC = ("https://www.icao.int/sites/default/files/APAC/APAC-ANP/"
        "APAC-new-eANP-Vol-II_October-2026.pdf")

# Dated extracts of rows explicitly identifying an ILS localizer, end and
# category. The first field is the exact location indicator used in the URL.
LOCALIZERS = {
    "AMD": ("VAAH", {"23": "I"}),
    "BBI": ("VEBS", {"14": "I"}),
    "BLR": ("VOBL", {"09L": "I", "27R": "I", "09R": "IIIB", "27L": "IIIB"}),
    "BOM": ("VABB", {"09": "I", "27": "I", "14": "I"}),
    "CCU": ("VECC", {"01R": "III", "19L": "III"}),
    "CJB": ("VOCB", {"23": "I"}),
    "COK": ("VOCI", {"09": "I", "27": "I"}),
    "GAU": ("VEGT", {"02": "I"}),
    "GOI": ("VOGO", {"08": "II", "26": "I"}),
    "HYD": ("VOHS", {"09L": "I", "09R": "III", "27L": "I"}),
    "IDR": ("VAID", {"25": "I"}),
    "IXC": ("VICG", {"11": "I"}),
    "JAI": ("VIJP", {"26": "III"}),
    "LKO": ("VILK", {"27": "IIIB"}),
    "MAA": ("VOMM", {"07": "I", "25": "I"}),
    "NAG": ("VANP", {"32": "I"}),
    "NMI": ("VANM", {"08": "I", "26": "I"}),
    "PAT": ("VEPT", {"25": "I"}),
    "PNQ": ("VAPO", {"28": "II"}),
    "RPR": ("VERP", {"24": "II"}),
    "TRV": ("VOTV", {"32": "I"}),
    "VNS": ("VEBN", {"27": "I"}),
    "CNX": ("VTCC", {"36": "I"}),
    "DMK": ("VTBD", {"03L": "I", "21L": "I", "21R": "II"}),
    "HDY": ("VTSS", {"26": "I"}),
    "HKT": ("VTSP", {"27": "I"}),
    "KBV": ("VTSG", {"32": "I"}),
}


def src(title: str, url: str) -> dict:
    return {"title": title, "url": url}


def ends(**values: str) -> list[dict]:
    return [{"end": end, "category": "CAT " + category}
            for end, category in values.items()]


def airservices(chart: str, label: str) -> dict:
    return src("Airservices Australia · " + label + " · 26 Nov 2026",
               AU + "dap/" + chart + "_26NOV2026.pdf")


def build() -> dict:
    items = {
        "BKK": {
            "grade": "4F",
            "approaches": ends(**{"01": "II", "19": "II", "02R": "II", "20L": "II"}),
            "noteZh": "泰国航空无线电公司公布的机场基准代码为 4F。泰国航行资料仅在这四个方向列明 II 类 ILS 进近。02L/20R 的灯光等级不作为 ILS 依据。",
            "note": "AEROTHAI identifies the airport reference code as 4F. The Thai AIP lists CAT II ILS procedures for these four directions. Lighting classifications for 02L/20R do not establish ILS capability.",
            "sources": [
                src("AEROTHAI · VTBS runway 20R site report · p. 2",
                    "https://www.aerothai.co.th/pcure57/uploads/20241126125343/document4.pdf#page=2"),
                src("CAAT · VTBS AD 2.19 / 2.24 · 26 Nov 2026",
                    "https://aip.caat.or.th/2026-11-26-AIRAC/html/eAIP/VT-AD-2.VTBS-en-GB.html"),
            ],
        },
        "FUK": {
            "plannedGrade": "4E",
            "approaches": ends(**{"16L": "I", "34R": "I"}),
            "noteZh": "机场规程列明 16L、34R 两端的 I 类 ILS。亚太区规划表仍列旧编号 16/34，4E 只作规划参考，不据此标注新跑道。",
            "note": "The airport's published regulations list CAT I ILS for 16L and 34R. The APAC plan still uses the older 16/34 designation. Its 4E reference is not applied to the new runway.",
            "sources": [
                src("Fukuoka International Airport · Service regulations · 1 Apr 2025 · p. 2",
                    "https://www.fukuoka-airport.jp/uploads/2025/03/Fukuoka_Airport_Service_Regulations.pdf#page=2"),
                src("ICAO APAC ANP II · AOP II-1 · October 2026 · p. 25", APAC + "#page=25"),
            ],
        },
        "DEL": {
            "approaches": ends(**{
                "09": "I", "27": "I", "10": "III", "28": "III",
                "11L": "III", "29R": "III", "11R": "III", "29L": "III",
            }),
            "noteZh": "按印度航行资料 AD 2.19 公布的 ILS 设备类别。低能见度运行程序还列明六个 II/III 类方向。",
            "note": "Equipment classifications follow India AIP AD 2.19. Low-visibility procedures separately identify the six CAT II/III directions.",
            "sources": [
                src("Airports Authority of India · VIDP AD 2.19 · eAIP 10/2026",
                    "https://aim-india.aai.aero.in/eaip/eaip-v2-10-2026/eAIP/IN-AD%202.1VIDP-en-GB.html"),
            ],
        },
        "TPE": {
            "approaches": ends(**{"05L": "II", "23R": "II", "05R": "II", "23L": "II"}),
            "noteZh": "按台北飞行情报区航行资料 AD 2.19 的 ILS 设备类别。机场等级的旧规划表不作为现状认定。",
            "note": "These are ILS facility categories from Taipei FIR AIP AD 2.19. The older regional plan does not establish current airport certification.",
            "sources": [
                src("CAA · Taipei FIR AIP · RCTP AD 2.19 · 29 Oct 2026",
                    "https://ais.caa.gov.tw/eaip/AIRAC%20AIP%20AMDT%2005-26_2026_10_29/eAIP/"
                    "RC-AD%202%20RCTP%20%E8%87%BA%E7%81%A3%E6%A1%83%E5%9C%92%E5%9C%8B%E9%9A%9BTAIPEI-TAIWAN%20TAOYUAN%20INTL-en-GB.html"),
            ],
        },
        "SIN": {
            "grade": "4F",
            "approaches": ends(**{"02L": "II", "20R": "I", "02C": "I", "20C": "II"}),
            "noteZh": "樟宜机场集团公布机场基准代码 4F。2026 年 10 月航行资料仅在 02L、20C 列明 II 类运行。未将民航暂不可用的 02R/20L 计入。",
            "note": "Changi Airport Group publishes a 4F airport reference code. In the October 2026 AIP, CAT II operations are limited to 02L and 20C. The 02R/20L pair is excluded because it is unavailable for civil use in this edition.",
            "sources": [
                src("Changi Airport Group · Safety management presentation · p. 3",
                    "https://www.gov.br/anac/pt-br/assuntos/seguranca-operacional/eventos-e-capacitacao/"
                    "sms-brazil/2016/palestra-4-cag-implementation-of-sms-at-changi-airport.pdf#page=3"),
                src("CAAS · Singapore AIP · WSSS low visibility §1.3.1 · 29 Oct 2026",
                    SG + "SG-amdt.pdf#page=42"),
                *[src("CAAS · WSSS IAC-" + str(n) + " · RWY " + end,
                      SG + f"SG-AD-2-WSSS-AD-2-WSSS-IAC-{n}.pdf")
                  for n, end in [(1, "02L"), (2, "02C"), (5, "20R"), (6, "20C")]],
            ],
        },
        "SYD": {
            "approaches": [
                {"end": "16L", "category": "SA CAT II"},
                {"end": "34R", "category": "SA CAT II"},
                {"end": "16R", "category": "CAT II"},
                {"end": "34L", "category": "CAT II"},
            ],
            "noteZh": "SA 表示需特别授权。16L、34R 的 II 类程序标有 SA。16R、34L 同时列普通和特别授权 II 类程序。07/25 的图上未注明类别。",
            "note": "SA indicates special authorisation. The CAT II procedures for 16L and 34R are marked SA. Both standard and SA CAT II procedures are listed for 16R and 34L. No category was taken from unlabelled 07/25 charts.",
            "sources": [
                src("Airservices Australia · YSSY ERSA · 26 Nov 2026 · p. 6",
                    AU + "ersa/FAC_YSSY_26NOV2026.pdf#page=6"),
                *[airservices("SSYII" + n + "-183", "YSSY ILS " + end)
                  for n, end in [("20", "16R"), ("21", "34L"), ("22", "16L"), ("23", "34R")]],
            ],
        },
        "MEL": {
            "approaches": ends(**{"16": "IIIB"}),
            "noteZh": "墨尔本 16 端 ILS-Z 程序列出 II 类及 IIIB 类标准。其余跑道端未由灯光类别反推 ILS 等级。",
            "note": "Melbourne's ILS-Z procedure for runway 16 publishes CAT II and IIIB minima. No ILS category was inferred from lighting at other runway ends.",
            "sources": [
                airservices("MMLII04-186", "YMML ILS-Z RWY 16 · sheet 2"),
                src("Airservices Australia · YMML ERSA · 26 Nov 2026 · p. 8",
                    AU + "ersa/FAC_YMML_26NOV2026.pdf#page=8"),
            ],
        },
        "KUL": {
            "approaches": ends(**{
                "14L": "I", "32R": "I", "14R": "I", "32L": "I", "15": "I", "33": "I",
            }),
            "noteZh": "马来西亚航行资料 AD 2.19 列明六个 ILS/DME 台的设备类别。按 2026 年 11 月版，不沿用较早补编中的设备说明。",
            "note": "Six ILS/DME facilities are listed in Malaysia AIP AD 2.19. Categories follow the November 2026 edition.",
            "sources": [
                src("CAAM · Malaysia AIP · WMKK AD 2.19 · 3 Nov 2026",
                    "https://aip.caam.gov.my/aip/eAIP/2026-11-03/html/eAIP/WM-AD-2.WMKK-en-MS.html"),
            ],
        },
    }
    for iata, (icao, codes) in LOCALIZERS.items():
        if icao.startswith("VT"):
            ref = src(
                f"CAAT · {icao} AD 2.19 / 2.24 · 26 Nov 2026",
                f"https://aip.caat.or.th/2026-11-26-AIRAC/html/eAIP/VT-AD-2.{icao}-en-GB.html",
            )
        else:
            ref = src(
                f"Airports Authority of India · {icao} AD 2.19 · eAIP 10/2026",
                f"https://aim-india.aai.aero.in/eaip/eaip-v2-10-2026/eAIP/IN-AD%202.1{icao}-en-GB.html",
            )
        items[iata] = {
            "approaches": ends(**codes),
            "noteZh": "仅列航行资料明确注明的 ILS 方向与类别。未列方向不表示没有进近程序。",
            "note": "Only explicitly identified ILS runway ends and categories are included. Other approaches may exist.",
            "sources": [ref],
        }
    return {code: {**item, "verified": "2026-12-18"} for code, item in sorted(items.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = build()
    airports = {r["iata"]: r for r in json.loads((BASE / "airports.json").read_bytes())}
    for code, item in rows.items():
        if code in LOCALIZERS and airports[code]["icao"] != LOCALIZERS[code][0]:
            raise ValueError(f"ICAO mismatch for {code}")
        if "grade" in item and not re.fullmatch(r"[1-4][A-F]", item["grade"]):
            raise ValueError(f"Invalid reference code for {code}")
        if not item["sources"] or not all(s["url"].startswith("https://") for s in item["sources"]):
            raise ValueError(f"Missing evidence for {code}")
        end_ids = {e for r in airports[code]["runways"] for e in r["ends"].split("/")}
        approaches = item.get("approaches", [])
        labels = {e["end"] for e in approaches}
        if len(labels) != len(approaches) or not labels.issubset(end_ids):
            raise ValueError(f"Invalid runway codes for {code}")
        if not all(re.fullmatch(r"(?:SA )?CAT (?:I|II|III[ABC]?)", e["category"])
                   for e in approaches):
            raise ValueError(f"Unexpected ILS reference for {code}")
    if args.check:
        if json.loads(OUTPUT.read_bytes()) != rows:
            raise ValueError("Stale grades-asia-extra.json")
    else:
        OUTPUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(len(rows), "airports,", sum(len(r.get("approaches", [])) for r in rows.values()), "directions.")


if __name__ == "__main__":
    main()
