"""Reconcile reviewed through products with the exact, dated physical sectors of a historical week."""

from __future__ import annotations

import csv
import gzip
import itertools
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

if __package__:
    from .normalize import ROOT, STRENGTH, normalize
    from .settings import station_file
else:
    from normalize import ROOT, STRENGTH, normalize
    from settings import station_file


def published_paths(week):
    paths = set()
    for source in sorted((ROOT / "data/verified").glob("*/schedules.json")):
        book = json.loads(source.read_bytes())
        if abs((date.fromisoformat(book["week"]) - week).days) > 7:
            continue
        for route in book["routes"]:
            for f in route["flights"]:
                if f.get("via"):
                    path = (route["from"], *f["via"], route["to"])
                    paths.add((f["airline"], f["number"], path))
    return sorted(paths)


def adjacent_days(base, monday, needed):
    # The first leg must depart during the selected week. A later leg can
    # depart on a different local date, even on the preceding calendar day.
    if not needed:
        return []
    files = set()
    for a, b, _, _ in needed:
        files.add(base / "raw/departure" / station_file(a))
        files.add(base / "raw/arrival" / station_file(b))
    target = {(a, b, n) for a, b, _, n in needed}
    rows = []
    start, end = monday - timedelta(days=1), monday + timedelta(days=8)
    for path in sorted(files):
        if not path.exists():
            continue
        with gzip.open(path) as f:
            for row in json.load(f):
                dep = row.get("departure") or {}
                local = (dep.get("scheduledTime") or "")[:10]
                if not local or str(monday) <= local < str(monday + timedelta(days=7)):
                    continue
                key = (
                    dep.get("iataCode"),
                    (row.get("arrival") or {}).get("iataCode"),
                    (row.get("flight") or {}).get("iataNumber"),
                )
                if tuple((v or "").upper() for v in key) in target:
                    rows.append(row)
    if not rows:
        return []
    work = base / "_work"
    work.mkdir(exist_ok=True)
    raw = work / "connection-padding.json"
    result = work / "connection-padding.jsonl"
    raw.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf8")
    try:
        normalize([raw], result, start, end, "local", True, True)
    except ValueError as e:
        if str(e).startswith("No eligible history."):
            return []
        raise
    with result.open(encoding="utf8") as file:
        return [json.loads(line) for line in file]


def minutes(clock):
    hour, minute = map(int, clock.split(":"))
    return hour * 60 + minute


def connect(index, path, airline, number, day):
    """Require one consistent next flight in each stop's own local time."""
    a, b = path[:2]
    first = index.get((a, b, airline, number, day))
    if not first or not first.get("arrives"):
        return None
    legs = [first]
    current_day = day
    for a, b in itertools.pairwise(path[1:]):
        arrival_day = current_day + int(legs[-1]["arrivalDay"])
        options = []
        for change in (0, 1):
            d = arrival_day + change
            nxt = index.get((a, b, airline, number, d))
            if not nxt or not nxt.get("arrives"):
                continue
            wait = minutes(nxt["departs"]) + change * 1440 - minutes(legs[-1]["arrives"])
            if 20 <= wait <= 300:
                options.append((d, nxt))
        if len(options) != 1:
            return None
        current_day, sector = options[0]
        legs.append(sector)
    offset = current_day - day + int(legs[-1]["arrivalDay"])
    if not -1 <= offset <= 3:
        return None
    return {
        "airline": airline,
        "number": number,
        "via": list(path[1:-1]),
        "departs": first["departs"],
        "arrives": legs[-1]["arrives"],
        "arrivalDay": offset,
        "type": first["type"],
        **({"basis": first["basis"]} if first["basis"] else {}),
        "historySource": "edge",
        "movement": min((f["movement"] for f in legs), key=STRENGTH.get),
        "sectors": [[r["departs"], r["arrives"], int(r["arrivalDay"])] for r in legs],
    }


def write_through(base: Path, week: date, digest: str):
    paths = published_paths(week)
    needed = {(a, b, al, num) for al, num, points in paths for a, b in itertools.pairwise(points)}
    targets = {(path[0], path[-1], al, num) for al, num, path in paths}
    index = {}
    with gzip.open(base / "weekly.csv.gz", "rt", encoding="utf8") as f:
        for row in csv.DictReader(f):
            k = row["from"], row["to"], row["airline"], row["number"]
            if k in needed or k in targets:
                for day in row["days"]:
                    index[(*k, int(day))] = row
    for row in adjacent_days(base, week, needed):
        d = (date.fromisoformat(row["date"]) - week).days + 1
        index[row["from"], row["to"], row["airline"], row["number"], d] = {
            **row,
            "movement": row["evidence"],
            "basis": "",
        }
    counts = Counter()
    candidates = defaultdict(list)
    for al, num, points in paths:
        for d in range(1, 8):
            a, b = points[0], points[-1]
            if (a, b, al, num, d) in index:
                counts["directConflict"] += 1
                continue
            trip = connect(index, points, al, num, d)
            if trip:
                candidates[a, b, num, d].append(trip)
    groups = defaultdict(lambda: defaultdict(str))
    for (a, b, _num, day), choices in sorted(candidates.items()):
        if len(choices) != 1:
            counts["ambiguous"] += 1
            continue
        groups[a + b][json.dumps(choices[0], sort_keys=True)] += str(day)
        counts["journeys"] += 1
    routes = {
        pair: [dict(json.loads(record), days=days) for record, days in services.items()]
        for pair, services in groups.items()
    }
    result = {
        "week": str(week),
        "weeklySha256": digest,
        "pairs": len(routes),
        **counts,
        "routes": routes,
    }
    (base / "through.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n", encoding="utf8", newline="\n"
    )
    print("Historical through services", len(routes), "pairs", dict(counts))
    return len(routes), counts["journeys"]
