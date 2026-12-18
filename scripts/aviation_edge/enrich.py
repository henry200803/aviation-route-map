"""Optional, bounded aircraft/track references. Does not create timetable rows."""

from __future__ import annotations

import argparse
import csv
import gzip
import re
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta

import requests

if __package__:
    from .collect import airport_list
    from .settings import ROOT, credential, station_file
else:
    from collect import airport_list
    from settings import ROOT, credential, station_file

STORE = ROOT / "data" / "aviation-edge"
API = "https://aviation-edge.com/v2/public/"
FOCUS = (
    "PVGLAX",
    "PVGAKL",
    "AKLEZE",
    "EZEAKL",
    "AKLPVG",
    "PVGCKG",
    "PVGCAN",
    "SHAPEK",
    "PEKSHA",
    "SYDMEL",
    "MELSYD",
    "PVGSIN",
    "SINSYD",
    "SYDSIN",
    "MELSIN",
    "SINMEL",
    "SINIST",
    "ISTSIN",
    "LHRGRU",
    "GRULHR",
    "TPELAX",
    "TPESFO",
    "TPESEA",
    "TPEJFK",
    "PVGSFO",
    "PVGSEA",
    "PVGDTW",
    "PVGDFW",
    "PVGJFK",
    "LAXPVG",
    "LHRJFK",
    "JFKLHR",
    "CANLAX",
    "SFOCAN",
    "PVGNRT",
    "PVGHND",
    "HKGJFK",
    "HKGDXB",
)


def requests_for_tracks(start):
    root = STORE / str(start)
    with gzip.open(root / "weekly.csv.gz", "rt", encoding="utf8") as fp:
        rows = [
            r
            for r in csv.DictReader(fp)
            if r["movement"] != "plan" and re.fullmatch(r"[A-Z0-9]{2}\d{1,4}", r["number"])
        ]
    # Prefer known high-traffic routes. At most one representative track for
    # most pairs; several operators on the requested example markets.
    likelihood = Counter()
    for r in rows:
        likelihood[r["from"] + r["to"], r["number"]] += len(r["days"])
    pref = {v: i for i, v in enumerate(FOCUS)}
    codes = {code: n for n, code in enumerate(airport_list())}

    def priority(r):
        pair = r["from"] + r["to"]
        index = pref.get(pair, 9999)
        return (
            index,
            -likelihood[(pair, r["number"])],
            codes.get(r["from"], 10000) + codes.get(r["to"], 10000),
            r["days"][0],
        )

    seen = set()
    for r in sorted(rows, key=priority):
        key = r["from"] + r["to"]
        if key in FOCUS[:8]:
            key += "/" + r["airline"]
        if key in seen:
            continue
        seen.add(key)
        day = str(start + timedelta(days=int(r["days"][0]) - 1))
        path = root / "tracks" / f"{r['from']}-{r['number']}-{day}.json.gz"
        yield (
            path,
            "flight_track_history",
            {"depIata": r["from"], "flightIata": r["number"], "depDate": day},
        )


def requests_for_equipment(day):
    root = STORE / "equipment" / str(day)
    for station in airport_list():
        yield (
            root / station_file(station),
            "flightsFuture",
            {"iataCode": station, "type": "departure", "date": str(day)},
        )


class AdaptiveBudget:
    """Share one throttle among workers. Recover from temporary bursts and
    obey the service's stated window without logging any response text."""

    def __init__(self, limit, rps):
        self.limit = limit
        self.floor = self.interval = 1 / rps
        self.lock = threading.Lock()
        self.calls = 0
        self.stopped = False
        self.after = 0.0
        self.good = 0

    def admit(self):
        while True:
            with self.lock:
                if self.stopped or self.calls >= self.limit:
                    return False
                now = time.monotonic()
                wait = self.after - now
                if wait <= 0:
                    self.calls += 1
                    self.after = now + self.interval
                    return True
            time.sleep(min(1, wait))

    def success(self):
        with self.lock:
            self.good += 1
            if self.good >= 12:
                self.interval = max(self.floor, self.interval * 0.85)
                self.good = 0

    def throttle(self, message, retry_after):
        unit = 60 if "minute" in message else 1 if "second" in message else 60
        count = re.search(r"\b(\d{1,4})\s+(?:api\s+)?(?:calls?|requests?|queries)", message)
        delay = int(retry_after) if str(retry_after).isdigit() else 0
        if count and int(count[1]):
            cap = int(count[1])
        else:
            cap = 0
        with self.lock:
            if self.after - time.monotonic() > self.interval + 0.5:
                return
            if cap:
                self.floor = max(self.floor, unit / cap)
            self.interval = max(self.floor, self.interval * 1.2 if not cap else self.interval)
            delay = max(delay, unit + 1)
            self.after = time.monotonic() + delay
            self.good = 0
            print(
                "Backoff",
                delay,
                "s, provider window",
                unit,
                "s, allowed requests",
                cap or "unspecified",
                flush=True,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracks", type=int, default=0)
    parser.add_argument("--week", type=date.fromisoformat, default=date(2026, 12, 7))
    parser.add_argument("--equipment", type=int, default=0)
    parser.add_argument(
        "--retry-empty", action="store_true", help="Re-query earlier empty equipment responses"
    )
    parser.add_argument("--reference-date", type=date.fromisoformat, default=date(2027, 1, 11))
    parser.add_argument("--max-calls", type=int, default=4)
    parser.add_argument("--rps", type=float, default=2)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if not 0 < args.rps <= 5 or min(args.tracks, args.equipment) < 0:
        parser.error("Invalid limits.")
    from itertools import islice, zip_longest

    plan = []
    index = STORE / "equipment" / str(args.reference_date) / "unavailable.txt"
    unavailable = set(index.read_text(encoding="ascii").split()) if index.exists() else set()
    for tr, eq in zip_longest(
        islice(requests_for_tracks(args.week), args.tracks),
        islice(requests_for_equipment(args.reference_date), args.equipment),
    ):
        for item in [tr, eq]:
            if item and not item[0].exists():
                if (
                    not args.retry_empty
                    and item[1] == "flightsFuture"
                    and item[2]["iataCode"] in unavailable
                ):
                    continue
                plan.append(item)
    print("Requests", len(plan), "limit", args.max_calls, flush=True)
    if not args.fetch or not plan:
        return
    if len(plan) > args.max_calls:
        parser.error("Requested scope exceeds budget. No calls made.")
    key = credential()
    budget = AdaptiveBudget(args.max_calls, args.rps)
    state = threading.local()

    def fetch(item, retry=3):
        path, endpoint, params = item
        if not budget.admit():
            return "held"
        if not hasattr(state, "s"):
            state.s = requests.Session()
        try:
            with state.s.get(
                API + endpoint, params={**params, "key": key}, timeout=(10, 40), allow_redirects=False
            ) as r:
                if r.status_code == 429 and retry:
                    budget.throttle("", r.headers.get("Retry-After", ""))
                    return fetch(item, retry - 1)
                if r.status_code in (401, 403, 429):
                    budget.stopped = True
                    return "stop"
                if r.status_code != 200:
                    return "failed"
                if key.encode() in r.content or len(r.content) > 25_000_000:
                    return "rejected"
                data = r.json()
                if not isinstance(data, list) or not data:
                    if isinstance(data, dict):
                        message = str(data.get("error", "")).lower()
                        if any(
                            x in message for x in ("per second", "per minute", "too many", "rate limit")
                        ):
                            if retry:
                                budget.throttle(message, r.headers.get("Retry-After", ""))
                                return fetch(item, retry - 1)
                            budget.stopped = True
                            return "rate_limit"
                        if re.search("key|subscription|exceeded|token", message):
                            budget.stopped = True
                            return "auth_or_quota"
                    budget.success()
                    return "unavailable"
                if endpoint == "flight_track_history" and not any(
                    row.get("flightPositions") for row in data
                ):
                    return "no_positions"
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(".part")
                tmp.write_bytes(gzip.compress(r.content, compresslevel=5, mtime=0))
                tmp.replace(path)
                budget.success()
                return endpoint
        except (ValueError, requests.RequestException):
            return "failed"

    summary = Counter()
    with ThreadPoolExecutor(args.workers) as pool:
        jobs = {pool.submit(fetch, q): q for q in plan}
        for i, job in enumerate(as_completed(jobs), 1):
            result = job.result()
            summary[result] += 1
            _, endpoint, params = jobs[job]
            if endpoint == "flightsFuture":
                if result == "unavailable":
                    unavailable.add(params["iataCode"])
                if result == endpoint:
                    unavailable.discard(params["iataCode"])
            if i % 25 == 0 or i == len(plan):
                print(i, dict(summary), "attempts", budget.calls, flush=True)
    if args.equipment:
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text("".join(k + "\n" for k in sorted(unavailable)), encoding="ascii", newline="\n")
    if budget.stopped:
        raise SystemExit("Provider rate or account error. No automatic retry.")


if __name__ == "__main__":
    main()
