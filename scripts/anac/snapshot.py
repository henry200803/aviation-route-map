"""Recreate the small, dated ANAC input used by the offline timetable build."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import struct
import urllib.request
import zlib
from datetime import date, datetime, timedelta
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
WEEK = date.fromisoformat(MANIFEST["week"])
ARCHIVE = HERE / f"siros-{WEEK}.zip"
BASE = "https://siros.anac.gov.br/siros/registros"
SERVICE_TYPES = {"REGULAR DE PASSAGEIROS DOMÉSTICA", "REGULAR DE PASSAGEIROS INTERNACIONAL"}


def get_bytes(folder: Path | None, name: str, url: str, digest: str, size: int) -> bytes:
    """Check the hash before decoding or parsing externally supplied content."""
    if folder is None:
        req = urllib.request.Request(url, headers={"Range": f"bytes=0-{size - 1}"})
        with urllib.request.urlopen(req, timeout=90) as response:
            data = response.read(size)
    else:
        with (folder / name).open("rb") as handle:
            data = handle.read(size)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Changed or incomplete input: {name}. Check sources.json and the file date.")
    return data


def read_prefix(data: bytes) -> list[list[str]]:
    # The public ZIP's first member is a single, date-sorted DEFLATE stream.
    # Only complete CSV lines are read. No files are extracted to disk.
    if data[:4] != b"PK\x03\x04" or data[8:10] != b"\x08\x00":
        raise ValueError("Unexpected SIROS ZIP format")
    name_len, extra = struct.unpack_from("<HH", data, 26)
    if data[30:30 + name_len] != b"voos.csv":
        raise ValueError("Expected voos.csv as the first ZIP member")
    content = zlib.decompressobj(-15).decompress(data[30 + name_len + extra:], 8 * 1024 * 1024)
    text = content[:content.rindex(b"\n")].decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text), delimiter=";", strict=True)
    if next(reader) != ["Importante: Horários em UTC"]:
        raise ValueError("Time convention changed")
    return list(reader)


def table(rows: list[list[str]], delimiter: str = ",") -> bytes:
    stream = io.StringIO(newline="")
    csv.writer(stream, delimiter=delimiter, lineterminator="\n").writerows(rows)
    return stream.getvalue().encode()


def extract(folder: Path | None) -> dict[str, bytes]:
    all_rows: list[list[str]] = []
    # Disjoint UTC reference dates. Dates after the cut-off use the latest
    # available filing. Local departure date is applied later in build.py.
    expected = WEEK - timedelta(days=1)
    for entry in MANIFEST["archives"]:
        day = date.fromisoformat(entry["date"])
        end = date.fromisoformat(entry["through"])
        if day != expected or end < day:
            raise ValueError(f"Gap or overlap in reference dates at {day}")
        name = f"voos_{day}.zip"
        url = f"{BASE}/voos/serie/{day.year}/{name}"
        data = get_bytes(folder, name, url, entry["prefixSha256"], entry["prefixBytes"])
        columns, *rows = read_prefix(data)
        if len(columns) != 12 or (all_rows and all_rows[0] != columns):
            raise ValueError(f"Unexpected fields in {name}")
        if not all_rows:
            all_rows.append(columns)
        counts = {}
        prev = day
        for row in rows:
            ref = datetime.strptime(row[0], "%d/%m/%Y %H:%M:%S").date()
            if len(row) != 12 or ref < prev:
                raise ValueError(f"Malformed or unsorted row in {name}")
            prev = ref
            if ref <= end:
                counts[ref.isoformat()] = counts.get(ref.isoformat(), 0) + 1
                all_rows.append(row)
        # Checking the following date prevents accepting a partial final day.
        if prev <= end or counts != entry["referenceRows"]:
            raise ValueError(f"Incomplete day in {name}: {counts}")
        expected = end + timedelta(days=1)
    if expected != WEEK + timedelta(days=8):
        raise ValueError("Missing last UTC boundary day")

    pax = [r for r in all_rows if r[11] in SERVICE_TYPES]
    needed = {
        "operators.csv": {r[1] for r in pax},
        "airports.csv": {r[k] for r in pax for k in (7, 9)},
    }
    files = {"voos.csv": table(all_rows, ";")}
    for name, keys in needed.items():
        spec = MANIFEST["directories"][name]
        data = get_bytes(folder, spec["file"], f'{BASE}/{spec["path"]}', spec["sha256"], spec["bytes"])
        # Quotes inside official aerodrome names are literal. The first two
        # fields are plain codes and are the only directory columns we use.
        reader = csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=";", quoting=csv.QUOTE_NONE)
        values = {r[0]: r[1] for r in reader if r[0] in keys}
        if set(values) != keys:
            raise ValueError(f"Missing mappings in {name}: {keys - values.keys()}")
        files[name] = table([["icao", "iata"], *[[k, values[k]] for k in sorted(keys)]])
    files["CREDIT.txt"] = (
        "Agência Nacional de Aviação Civil (Brazil) — SIROS\n"
        f"{BASE}/voos/serie/{WEEK.year}/\n"
        "Selected UTC reference dates with operator and airport code mappings.\n"
        "See scripts/anac/sources.json and docs/schedules-br.md for the source dates and changes.\n"
    ).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--source-dir", type=Path, help="Directory containing the pinned ANAC inputs")
    source.add_argument("--fetch", action="store_true", help="Read pinned inputs from ANAC")
    parser.add_argument("--check", action="store_true", help="Compare members with the committed extract")
    args = parser.parse_args()
    files = extract(args.source_dir)
    if args.check:
        with ZipFile(ARCHIVE) as archive:
            if any(archive.read(k) != value for k, value in files.items()):
                raise SystemExit("SIROS extract differs. Review the inputs before rebuilding.")
    else:
        with ZipFile(ARCHIVE, "w") as archive:
            for name, content in files.items():
                member = ZipInfo(name, (WEEK.year, WEEK.month, WEEK.day, 0, 0, 0))
                member.create_system = 3
                member.external_attr = 0o100644 << 16
                archive.writestr(member, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f"{ARCHIVE.name}: {len(files)} files")


if __name__ == "__main__":
    main()
