"""Verify or regenerate the lossless, versioned snapshot inventory. No network or credentials."""

import argparse
import gzip
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

if __package__:
    from .settings import station_file
else:
    from settings import station_file

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data/aviation-edge"
INVENTORY = STORE / "manifest.json"


def preserve_intermediates():
    """Also retain the exact early pilot and boundary rows for local reproducibility."""
    for work in sorted(STORE.glob("*/_work")):
        for file in sorted(work.glob("*.*")):
            if file.name not in {
                "sample.jsonl",
                "connection-padding.json",
                "connection-padding.jsonl",
                "audit.json",
            }:
                continue
            dest = work.parent / "checks" / (file.name + ".gz")
            dest.parent.mkdir(exist_ok=True)
            temp = dest.with_suffix(".part")
            with (
                file.open("rb") as src,
                temp.open("wb") as out,
                gzip.GzipFile(filename="", mode="wb", fileobj=out, compresslevel=5, mtime=0) as stream,
            ):
                shutil.copyfileobj(src, stream, 1024 * 1024)
            temp.replace(dest)


def inventory():
    files = {}
    counts = Counter()
    for path in sorted(STORE.rglob("*")):
        if "_work" in path.parts or not path.is_file() or path == INVENTORY or path.suffix == ".md":
            continue
        if path.suffix not in (".gz", ".txt", ".json", ".csv"):
            raise ValueError(f"Unexpected or unfinished data file {path.name}")
        name = path.relative_to(STORE).as_posix()
        size = path.stat().st_size
        if size >= 100 * 1024 * 1024:
            raise ValueError(f"Split before committing {name}")
        content = path.read_bytes()
        obj = {"bytes": size, "sha256": hashlib.sha256(content).hexdigest()}
        if path.suffix == ".gz":
            with gzip.open(path, "rb") as data:
                obj["unpackedSha256"] = hashlib.file_digest(data, "sha256").hexdigest()
                obj["unpackedBytes"] = data.tell()
        files[name] = obj
        part = name.split("/")
        counts["/".join(part[:-1]) or "."] += 1
    for edition in STORE.glob("*/period.json"):
        meta = json.loads(edition.read_bytes())
        prefix = edition.parent.name
        if files[prefix + "/weekly.csv.gz"]["sha256"] != meta["sha256"]:
            raise ValueError(f"Inconsistent weekly table in {prefix}")
        if (
            counts.get(prefix + "/raw/arrival", 0) + counts.get(prefix + "/raw/departure", 0)
            != meta["input"]["files"]
        ):
            raise ValueError("Changed airport inputs. Compile the complete week first.")
        through = json.loads((edition.parent / "through.json").read_bytes())
        if through["weeklySha256"] != meta["sha256"]:
            raise ValueError("The through itineraries do not match the weekly table")
        for direction in ("arrival", "departure"):
            missing = edition.parent / "unavailable" / (direction + ".txt")
            if not missing.is_file():
                continue
            stations = set(missing.read_text(encoding="ascii").split())
            for code in stations:
                if (edition.parent / "raw" / direction / station_file(code)).exists():
                    raise ValueError(f"Unexpected response for unavailable {direction} {code}")
    return {
        "version": 1,
        "fileCount": len(files),
        "bytes": sum(r["bytes"] for r in files.values()),
        "unpackedBytes": sum(r.get("unpackedBytes", r["bytes"]) for r in files.values()),
        "folders": dict(counts),
        "files": files,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="Update the snapshot manifest")
    args = cli.parse_args()
    if args.write:
        preserve_intermediates()
    actual = inventory()
    if args.write:
        INVENTORY.write_text(
            json.dumps(actual, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n"
        )
    elif json.loads(INVENTORY.read_bytes()) != actual:
        raise ValueError(
            "Incomplete or altered archive. Verify source files before regenerating the manifest."
        )
    print(
        f"{actual['fileCount']:,} files verified · {actual['bytes']:,} stored bytes · {actual['unpackedBytes']:,} unpacked bytes"
    )


if __name__ == "__main__":
    main()
