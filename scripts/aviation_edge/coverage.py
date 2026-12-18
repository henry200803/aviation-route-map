"""Classify absent historical markets from local files. Never treat a gap as proof of suspension."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from datetime import date, timedelta

if __package__:
    from .normalize import ROOT, Skip, candidate, references
else:
    from normalize import ROOT, Skip, candidate, references


def classify(evidence, a, b, arrivals, departures):
    if evidence["candidate"]:
        return "review"
    if evidence["unconfirmed_passenger_operator"]:
        return "operator"
    if evidence["cancelled"] and set(evidence) <= {"cancelled", "marketing"}:
        return "cancelled"
    if set(evidence) == {"marketing"}:
        return "marketing"
    if evidence["other_status"]:
        return "status"
    if evidence:
        return "screening"
    return "unavailable" if a not in departures and b not in arrivals else "absent"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--week", type=date.fromisoformat, required=True)
    args = ap.parse_args()
    base = ROOT / "data/aviation-edge" / str(args.week)
    refs = references()
    start = args.week
    end = args.week + timedelta(days=6)
    with gzip.open(base / "weekly.csv.gz", "rt", encoding="utf8") as fp:
        next(fp)
        seen = {(line[:3], line[4:7]) for line in fp}
    needed = refs.markets - seen
    evidence = defaultdict(Counter)
    departures, arrivals = set(), set()
    for file in sorted((base / "raw").glob("*/*.json.gz")):
        code = file.stem.split(".")[0].removeprefix("IATA-")
        (departures if file.parent.name == "departure" else arrivals).add(code)
        with gzip.open(file) as stream:
            for row in json.load(stream):
                dep = row.get("departure") or {}
                origin = (dep.get("iataCode") or "").upper()
                destination = ((row.get("arrival") or {}).get("iataCode") or "").upper()
                pair = origin, destination
                if pair not in needed:
                    continue
                local = (dep.get("scheduledTime") or "")[:10]
                if not str(start) <= local <= str(end):
                    continue
                try:
                    candidate(row, refs, start, end, "local", include_scheduled=True)
                    evidence[pair]["candidate"] += 1
                except Skip as rejection:
                    evidence[pair][rejection.args[0]] += 1
    report = {a + b: classify(evidence[a, b], a, b, arrivals, departures) for a, b in sorted(needed)}
    summary = Counter(report.values())
    out = {"week": str(start), "directions": len(report), "summary": dict(summary), "markets": report}
    (base / "coverage.json").write_text(
        json.dumps(out, separators=(",", ":")) + "\n", encoding="utf8", newline="\n"
    )
    print("Historical markets without a qualifying service", len(report), dict(summary))


if __name__ == "__main__":
    main()
