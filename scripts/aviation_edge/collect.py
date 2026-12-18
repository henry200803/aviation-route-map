"""Download a closed local week, with UTC boundary padding, resumably.

No network access occurs without --fetch. Each attempt, including retries, counts
against a run-level circuit breaker. Only public airport identifiers and dates
are written to the operational log.
"""

import argparse
import datetime as dt
import gzip
import json
import os
import re
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

if __package__:
    from .settings import BASE_URL, DAY, MAX_BYTES, ROOT, credential, station_file
else:
    from settings import BASE_URL, DAY, MAX_BYTES, ROOT, credential, station_file


def airport_list():
    m = json.loads((ROOT / "data/network/network.json").read_bytes())["airports"]
    stations = {code for code, v in m.items() if v["destinations"]}
    for file in (ROOT / "data/verified").glob("*/schedules.json"):
        stations.update(
            row["from"] for row in json.loads(file.read_bytes())["routes"] if row["flights"]
        )
    # Highest-impact gaps first. The smaller tail is also included.
    early = [
        "PVG",
        "SHA",
        "SYD",
        "MEL",
        "PEK",
        "PKX",
        "CAN",
        "TFU",
        "CTU",
        "SZX",
        "CKG",
        "WUH",
        "XIY",
        "HKG",
        "SIN",
        "AKL",
        "TPE",
        "HND",
        "NRT",
        "ICN",
        "BKK",
        "LHR",
        "JFK",
        "LAX",
        "SFO",
        "DXB",
        "IST",
        "CDG",
        "EZE",
        "GRU",
        "MUC",
        "FRA",
        "KMG",
        "ADD",
        "HGH",
        "HAK",
        "SHE",
        "TSN",
        "WNZ",
        "ZUH",
        "HRB",
        "TAO",
        "JNB",
        "DEL",
        "HKG",
        "CEB",
        "BNE",
        "MNL",
        "SGN",
        "HNL",
        "MAD",
    ]
    rank = {v: i for i, v in enumerate(early)}
    return sorted(
        stations,
        key=lambda code: (rank.get(code, len(early)), -(m.get(code, {}).get("weekly") or 0), code),
    )


def save_response(raw, path, key):
    if key.encode() in raw or len(raw) > MAX_BYTES:
        raise ValueError("Response failed integrity checks")
    entries = json.loads(raw)
    if not isinstance(entries, list):
        raise TypeError("Provider did not return a list")
    if any(not isinstance(r, dict) or not r.get("flight") for r in entries):
        raise ValueError("Invalid record shape")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".part")
    temp.write_bytes(gzip.compress(raw, compresslevel=5, mtime=0))
    os.replace(temp, path)
    return len(entries)


class Budget:
    def __init__(self, limit, rps):
        self.lock = threading.Lock()
        self.limit = limit
        self.interval = 1 / rps
        self.calls = 0
        self.stopped = False
        self.next = 0.0

    def admit(self):
        with self.lock:
            if self.stopped or self.calls >= self.limit:
                return False
            wait = self.next - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.next = time.monotonic() + self.interval
            self.calls += 1
            return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--week", type=dt.date.fromisoformat, required=True)
    ap.add_argument("--direction", choices=["departure", "arrival"], default="departure")
    ap.add_argument("--airports", nargs="+")
    ap.add_argument(
        "--corroborate",
        action="store_true",
        help="Cross-check stations that returned a departure board",
    )
    ap.add_argument("--limit", type=int)
    ap.add_argument("--max-calls", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6, choices=range(1, 13))
    ap.add_argument("--rps", type=float, default=2)
    ap.add_argument("--fetch", action="store_true")
    args = ap.parse_args()
    if args.week.weekday() != 0 or args.week + 7 * DAY > dt.date.today() - 3 * DAY:
        ap.error("Provide a closed Monday-based week, with reporting lag.")
    if not (0 < args.rps <= 5):
        ap.error("Choose a positive request rate of at most 5 per second.")
    codes = (
        airport_list() if not args.airports else list(dict.fromkeys(c.upper() for c in args.airports))
    )
    if args.corroborate:
        if args.direction != "arrival":
            ap.error("--corroborate needs --direction arrival")
        previous = ROOT / "data/aviation-edge" / str(args.week) / "raw/departure"
        priority = ["PEK", "PKX", "SHA", "PVG", "HKG", "TPE", "LHR", "GRU", "SYD", "MEL"]
        codes = list(dict.fromkeys([k for k in priority if k in codes] + codes))
        codes = [k for k in codes if (previous / station_file(k)).is_file()]
    codes = codes[: args.limit]
    if not codes or not all(re.fullmatch(r"[A-Z]{3}", x) for x in codes):
        ap.error("Unknown or empty station list")
    root = ROOT / "data/aviation-edge" / str(args.week)
    target = root / "raw" / args.direction
    missing_file = root / "unavailable" / (args.direction + ".txt")
    empty = set(missing_file.read_text(encoding="ascii").split()) if missing_file.exists() else set()
    pending = [k for k in codes if k not in empty and not (target / station_file(k)).is_file()]
    print(
        "stations",
        len(codes),
        "cached",
        len(codes) - len(pending),
        "pending",
        len(pending),
        "max calls",
        args.max_calls,
        flush=True,
    )
    if not args.fetch or not pending:
        return
    if len(pending) > args.max_calls:
        ap.error("Run exceeds cap; no requests made.")
    secret = credential()
    budget = Budget(args.max_calls, args.rps)
    state = threading.local()
    start = args.week - DAY
    end = args.week + (7 if args.direction == "departure" else 8) * DAY
    started = time.monotonic()

    def request(code):
        if not hasattr(state, "session"):
            state.session = requests.Session()
        params = {
            "code": code,
            "type": args.direction,
            "date_from": str(start),
            "date_to": str(end),
            "key": secret,
        }
        for attempt in range(2):
            if not budget.admit():
                return "held", 0
            status = "network"
            try:
                with state.session.get(
                    BASE_URL, params=params, timeout=(12, 90), allow_redirects=False
                ) as r:
                    status = r.status_code
                    if status == 200:
                        body = r.content
                        if body.lstrip().startswith(b"["):
                            count = save_response(body, target / station_file(code), secret)
                            return ("ok" if count else "empty"), count
                        try:
                            response = r.json()
                            error = str(response.get("error", response.get("message", ""))).lower()
                        except (ValueError, AttributeError):
                            return "invalid", 0
                        if any(
                            x in error
                            for x in (
                                "per second",
                                "per minute",
                                "rate limit",
                                "too many",
                                "per 1 second",
                            )
                        ):
                            if attempt == 0:
                                time.sleep(30)
                                continue
                            budget.stopped = True
                            return "rate_limit", 0
                        if any(
                            x in error
                            for x in ("token", "key", "exceeded", "subscription", "limit reached")
                        ):
                            budget.stopped = True
                            return "auth_or_quota", 0
                        return "provider_empty" if any(
                            x in error
                            for x in (
                                "no data",
                                "no older data",
                                "not found",
                                "no result",
                                "no flights",
                            )
                        ) else "error_object", 0
                    if status in (401, 403, 429):
                        budget.stopped = True
                        return "http_" + str(status), 0
                    if status < 500:
                        return "http_" + str(status), 0
            except (ValueError, TypeError):
                return "invalid", 0
            except requests.RequestException:
                status = "transport"
            if attempt == 0:
                time.sleep(3)
        return str(status), 0

    counts = Counter()
    total = 0
    log = ROOT / ".work/edge"
    log.mkdir(parents=True, exist_ok=True)
    with (
        (log / (str(args.week) + "-" + args.direction + "-requests.tsv")).open(
            "a", encoding="utf8"
        ) as out,
        ThreadPoolExecutor(max_workers=args.workers) as pool,
    ):
        work = {pool.submit(request, k): k for k in pending}
        for i, job in enumerate(as_completed(work), 1):
            code = work[job]
            status, n = job.result()
            counts[status] += 1
            total += n
            if status == "provider_empty":
                empty.add(code)
                missing_file.parent.mkdir(parents=True, exist_ok=True)
                missing_file.write_text("\n".join(sorted(empty)) + "\n", encoding="ascii", newline="\n")
            print(code, status, n, sep="\t", file=out, flush=True)
            if i <= 6 or i % 25 == 0 or i == len(work):
                print(
                    int(time.monotonic() - started),
                    "s",
                    i,
                    "of",
                    len(work),
                    "requests",
                    budget.calls,
                    "rows",
                    total,
                    dict(counts),
                    flush=True,
                )
    if budget.stopped:
        raise SystemExit("Stopped on provider error or quota. Inspect counts before resuming.")


if __name__ == "__main__":
    main()
