# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf==1.28.2"]
# ///
"""Extract dated passenger facts from the public Air Guilin season timetable."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import urllib.request
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://www.airguilin.com/gtair/webfile/static_term/Air%20Guilin%20Flight%20Timetable2026.pdf?siteId=15"
HASH = "94b0da92ecd613251868a04f6cc89586deb984631da23ca01ccdafebb7c97e71"
START = dt.date(2026, 12, 14)
OUTPUT = ROOT / "data/verified/gt/schedules.json"
CITIES = dict(pair.split("=") for pair in """
北海=BHY 成都天府=TFU 重庆=CKG 大连=DLC 大同=DAT 贵阳=KWE 桂林=KWL 哈尔滨=HRB 海口=HAK
济南=TNA 荆州=SHS 昆明=KMG 南通=NTG 青岛=TAO 琼海=BAR 三亚=SYX 厦门=XMN 沈阳=SHE
唐山=TVS 铜仁=TEN 芜湖=WHA 西安=XIY 西双版纳=JHG 忻州=WUT 盐城=YNZ 银川=INC
长沙=CSX 郑州=CGO 珠海=ZUH
""".split())
DATE = r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"
RECORD = re.compile(
    r"(GT\d{4})\s+([1-7]+)\s+([^\n]+)\s+(\d{3,4})\s+(\d{3,4})\s+([^\n]+)\s+"
    + DATE + r"\s*[-—]\s*" + DATE
)


def clock(t: str) -> str:
    return dt.datetime.strptime(t.zfill(4), "%H%M").time().strftime("%H:%M")


def extract(text: str) -> dict:
    matches = RECORD.findall(text)
    if len(matches) != len(re.findall(r"(?m)^GT\d{4}\s*$", text)) or len(matches) != 94:
        raise ValueError("Upstream layout or record count changed")
    instances = defaultdict(list)
    for number, days, origin, leave, arrive, destination, *date in matches:
        valid_from = dt.date(*map(int, date[:3]))
        valid_to = dt.date(*map(int, date[3:]))
        for d in map(int, days):
            if valid_from <= START + dt.timedelta(days=d - 1) <= valid_to:
                instances[number, d].append(
                    (CITIES[origin.strip()], CITIES[destination.strip()], clock(leave), clock(arrive))
                )
    # Only records published as whole flights can become through services.
    # Check the same dated operating number's segments for the actual stop.
    patterns = defaultdict(set)
    for (number, day), legs in instances.items():
        if len(legs) not in (1, 3):
            raise ValueError(f"Review {number} {day}")
        via_count = 0
        for a, b, leave, arrive in legs:
            via = [x for f, x, t, _ in legs if f == a and x != b and t == leave
                   and any(q == x and y == b and h == arrive for q, y, _, h in legs)]
            if len(via) > 1:
                raise ValueError("Ambiguous intermediate airport")
            via_count += int(bool(via))
            patterns[a, b, number, leave, arrive, tuple(via)].add(day)
        if (len(legs) == 3) != (via_count == 1):
            raise ValueError("Through itinerary not reconciled")
    routes = {}
    for (a, b, number, leave, arrive, via), days in sorted(patterns.items()):
        item = routes.setdefault((a, b), {
            "from": a, "to": b, "complete": False, "sources": ["gt"], "flights": [],
        })
        flight = dict(airline="GT", number=number, type="", days="".join(map(str, sorted(days))),
                      departs=leave, arrives=arrive, arrivalDay=int(arrive < leave))
        if via:
            flight["via"] = list(via)
        item["flights"].append(flight)
    return {
        "week": START.isoformat(),
        "sources": {"gt": {"title": "Air Guilin · 2026–27 winter timetable", "url": SOURCE, "quality": "official"}},
        "routes": list(routes.values()),
    }


def main():
    import pymupdf
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = args.pdf.read_bytes() if args.pdf else urllib.request.urlopen(SOURCE, timeout=40).read()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("Source digest changed; verify the season and airport codes")
    with pymupdf.open(stream=raw, filetype="pdf") as file:
        result = extract("\n".join(p.get_text() for p in file))
    if args.check:
        if json.loads(OUTPUT.read_bytes()) != result:
            raise ValueError("Stale schedule")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(len(result["routes"]), "dated directional pairs")


if __name__ == "__main__":
    main()
