"""Collect only the current Klasifikasi field from Indonesian DGCA profiles.

Offline validation is the default. Online refresh uses public human-readable
pages, observes robots exclusions, never accesses API endpoints, and rates
all requests through a shared gate.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib import error, request, robotparser

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public/data"
OUTPUT = PUBLIC / "grades-indonesia.json"
HOST = "https://hubud.kemenhub.go.id"
DIRECTORY = HOST + "/daftar-bandara?page="
TERMS = HOST + "/syarat-ketentuan"
CREDIT = "Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI"
UA = "AirAtlas/0.1 (educational airport reference check)"
RULES = robotparser.RobotFileParser()
GATE = threading.Lock()
NEXT = 0.0
STOP = threading.Event()


def fetch(url: str) -> str:
    global NEXT
    if url != HOST + "/robots.txt" and not RULES.can_fetch(UA, url):
        raise ValueError("robots exclusion")
    with GATE:
        if STOP.is_set():
            raise ValueError("service requested a stop")
        # One start per 1.5 seconds for the whole host, with <= 3 in flight.
        delay = NEXT - time.monotonic()
        if delay > 0:
            threading.Event().wait(delay)
        NEXT = time.monotonic() + max(1.5, RULES.crawl_delay(UA) or 0)
    try:
        q = request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,text/plain"})
        with request.urlopen(q, timeout=12) as response:
            if not response.geturl().startswith(HOST + "/"):
                raise ValueError("unexpected origin")
            return response.read(2_500_000).decode("utf-8")
    except error.HTTPError as exc:
        if exc.status in (401, 403, 429, 503):
            STOP.set()
        raise


def clean(raw: str) -> str:
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", raw)).split())


def listing(page: int, known: dict) -> dict:
    page_html = fetch(DIRECTORY + str(page))
    out = {}
    for tr in re.findall(r"<tr\b.*?</tr>", page_html, re.I | re.S):
        cells = re.findall(r"<td\b.*?>(.*?)</td>", tr, re.I | re.S)
        if len(cells) < 3:
            continue
        icao, iata = map(clean, cells[:2])
        link = re.search(r'href="https://hubud\.kemenhub\.go\.id/bandara/(\d+)"', tr)
        if known.get(iata) == icao and link:
            out[iata] = int(link[1])
    return out


def classification(code: str, icao: str, profile: int) -> dict:
    page = HOST + "/bandara/" + str(profile)
    text = clean(re.sub(r"<(style|script)\b.*?</\1>", " ", fetch(page), flags=re.I | re.S))
    if not re.search(rf"Kode ICAO {icao} Kode IATA {code}\b", text):
        raise ValueError("profile identity mismatch")
    found = re.findall(r"\bKlasifikasi\s+([1-4][A-F])\b", text)
    if len(found) != 1:
        raise ValueError("no unique Klasifikasi")
    return {
        "grade": found[0],
        "system": "DGCA Indonesia",
        "note": "Classification as published by the Indonesian DGCA. Aircraft and rescue categories are separate fields.",
        "noteZh": "按印度尼西亚民航总局机场档案的 Klasifikasi 栏登记，未使用关键机型或消防救援类别推算。",
        "verified": dt.datetime.now(dt.timezone.utc).date().isoformat(),
        "sources": [
            {"title": CREDIT + " · " + icao + " · Klasifikasi", "url": page},
            {"title": "DGCA Indonesia · Syarat & Ketentuan", "url": TERMS},
        ],
    }


def sync(known: dict) -> dict:
    RULES.parse(fetch(HOST + "/robots.txt").splitlines())
    terms = clean(fetch(TERMS))
    expected = ("18 Juli 2025", "Pengambilan Data Berlebihan", "komersialisasi berbayar", CREDIT)
    if not all(label in terms for label in expected):
        raise ValueError("Review updated terms before proceeding")
    profiles = {}
    result = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        # The public directory lists 596 facilities, ten per page. Fetch
        # details only for confirmed passenger-network IATA/ICAO pairs.
        pages = {pool.submit(listing, no, known): no for no in range(1, 61)}
        for n, job in enumerate(as_completed(pages), 1):
            try:
                batch = job.result()
                profiles.update(batch)
            except (OSError, ValueError) as exc:
                print("Directory", pages[job], str(exc), flush=True)
            if n % 10 == 0:
                print(f"Directory {n}/60. Matched {len(profiles)} airports", flush=True)
        if STOP.is_set() or not profiles:
            raise ValueError("No valid directory index")
        jobs = {pool.submit(classification, i, known[i], p): i for i, p in profiles.items()}
        for n, job in enumerate(as_completed(jobs), 1):
            code = jobs[job]
            try:
                result[code] = job.result()
            except (OSError, ValueError) as exc:
                print("Profile", code, str(exc), flush=True)
            if n % 10 == 0:
                print(f"Profiles {n}/{len(jobs)}. Found {len(result)} grades", flush=True)
        if STOP.is_set() or not result:
            raise ValueError("Incomplete fetch; preserve existing release")
    return dict(sorted(result.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--refresh", action="store_true")
    action.add_argument("--check", action="store_true", help="check committed file without fetching")
    args = parser.parse_args()
    airports = json.loads((PUBLIC / "airports.json").read_bytes())
    index = json.loads((ROOT / "data/network/network.json").read_bytes())["airports"]
    existing = json.loads(OUTPUT.read_bytes()) if OUTPUT.is_file() else {}
    known = {a["iata"]: a["icao"] for a in airports
             if a["country"] == "ID" and a["icao"] and a["iata"] in index}
    items = sync(known) if args.refresh else existing
    if not items or set(existing) - set(items):
        raise ValueError("Empty or unexpectedly smaller result set")
    seen_urls = set()
    for iata, item in items.items():
        if set(item) != {"grade", "system", "note", "noteZh", "verified", "sources"}:
            raise ValueError(f"Unexpected fields for {iata}")
        title = item["sources"][0]["title"]
        link = item["sources"][0]["url"]
        if iata not in known or known[iata] not in title or CREDIT not in title:
            raise ValueError(f"Source mismatch for {iata}")
        if not re.fullmatch(r"[1-4][A-F]", item["grade"]):
            raise ValueError(f"Unknown classification for {iata}")
        if not link.startswith(HOST + "/bandara/") or not link.split("/")[-1].isdigit():
            raise ValueError(f"Unexpected URL for {iata}")
        if link in seen_urls:
            raise ValueError(f"Duplicate airport URL for {iata}")
        seen_urls.add(link)
        if item["sources"][1]["url"] != TERMS:
            raise ValueError(f"Missing terms for {iata}")
        if not item["note"] or not item["noteZh"] or not dt.date.fromisoformat(item["verified"]):
            raise ValueError(f"Missing record information for {iata}")
    if args.refresh and not args.check:
        OUTPUT.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(len(items), "classifications.", "Unresolved:", sorted(set(known) - set(items)))


if __name__ == "__main__":
    main()
