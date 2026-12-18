"""Surface candidate passenger services missing from the base market list. Never auto-publish."""

import csv
import gzip
import json
from collections import defaultdict
from datetime import date, timedelta

if __package__:
    from .cargo_cn import exclude
    from .normalize import ROOT, Skip, candidate, references
else:
    from cargo_cn import exclude
    from normalize import ROOT, Skip, candidate, references


def audit(week):
    start = date.fromisoformat(week)
    end = start + timedelta(days=6)
    refs = references()
    known = refs.markets | refs.nonstop
    evidence = defaultdict(set)
    root = ROOT / "data/aviation-edge" / week / "raw"
    for source in sorted(root.glob("*/*.json.gz")):
        with gzip.open(source) as f:
            for row in json.load(f):
                if row.get("codeshared") is not None:
                    continue
                a = ((row.get("departure") or {}).get("iataCode") or "").upper()
                b = ((row.get("arrival") or {}).get("iataCode") or "").upper()
                if (a, b) in known or a not in refs.airports or b not in refs.airports or a == b:
                    continue
                refs.nonstop.add((a, b))
                try:
                    d, a, b, n, op, *_, _movement = candidate(row, refs, start, end, "local")
                except Skip:
                    continue
                if not exclude(op, n, a, b):
                    evidence[a, b, n, op].add(d)
    return evidence


def main():
    earlier = audit("2026-09-21")
    recent = audit("2026-12-07")
    airports = references().airports
    path = ROOT / "data/aviation-edge/unlisted-audit.csv"
    with path.open("w", encoding="utf8", newline="") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(
            [
                "from",
                "to",
                "number",
                "operator",
                "origin_market",
                "destination_market",
                "days_september",
                "days_december",
            ]
        )
        selected = 0
        for k in sorted(earlier.keys() & recent.keys()):
            if min(len(earlier[k]), len(recent[k])) < 2:
                continue
            out.writerow(
                [
                    *k,
                    airports[k[0]]["country"],
                    airports[k[1]]["country"],
                    len(earlier[k]),
                    len(recent[k]),
                ]
            )
            selected += 1
    print(selected, "unlisted candidate numbers. Two weeks with at least two qualifying dates each.")


if __name__ == "__main__":
    main()
