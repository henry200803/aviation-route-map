"""Check staged blobs for size, missing snapshots and accidental credentials.

Can run in CI without a credential. With .env.local the literal key is also
checked inside gzip and zip payloads. Never echo matched content to stdout.
"""

from __future__ import annotations

import gzip
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from aviation_edge.settings import ROOT, credential


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def blobs():
    for entry in git("ls-files", "-s", "-z").split(b"\0"):
        if not entry:
            continue
        ref, name = entry.split(b"\t", 1)
        mode, oid, stage = ref.decode("ascii").split()
        if stage != "0" or mode == "160000":
            raise ValueError("Resolve all conflicts and include snapshots as regular Git files")
        yield oid, name.decode("utf8")


def scan(stream, key, name):
    # Keep short overlaps across reads, including in large compressed files.
    tail = b""
    while part := stream.read(1024 * 1024):
        block = tail + part
        if key and key in block:
            raise ValueError(f"Local API credential in {name}")
        if (b"AVIATION_EDGE_API_KEY" in block or b"key=" in block) and re.search(
            rb"(?:AVIATION_EDGE_API_KEY\s*=\s*['\"]?|[?&]key=)[0-9a-zA-Z_-]{6,}-[0-9a-zA-Z_-]{6,}",
            block,
        ):
            raise ValueError(f"Review a possible embedded credential in {name}")
        tail = block[-1024:]


def check():
    key = None
    if os.getenv("AVIATION_EDGE_API_KEY") or (ROOT / ".env.local").exists():
        try:
            key = credential().encode("utf8")
        except ValueError:
            pass
    items = list(blobs())
    if not items:
        raise ValueError("No staged files")
    names = {name for _, name in items}
    for rel in ("data/aviation-edge", "data/carrier-icons", "data/verified", "public/data"):
        for file in (ROOT / rel).rglob("*"):
            if not file.is_file() or "_work" in file.parts or "packs" in file.parts:
                continue
            if file.relative_to(ROOT).as_posix() not in names:
                raise ValueError(f"Untracked snapshot under {rel}. Add it before committing.")
    for _, name in items:
        path = Path(name)
        if any(
            re.fullmatch(r"(?:COM[1-9]|LPT[1-9]|PRN|CON|AUX|NUL)(?:\..*)?", part, re.IGNORECASE)
            for part in path.parts
        ):
            raise ValueError(f"Windows device name in {name}")
        if path.name.lower().startswith(".env") and name != ".env.example":
            raise ValueError("Environment file in the Git index")
        if path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"} or path.parts[0] in {
            ".work",
            "dist",
            ".cache",
            "node_modules",
            "output",
        }:
            raise ValueError(f"Unexpected staged file {name}")
    total = largest = 0
    with subprocess.Popen(
        ["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=ROOT
    ) as process:
        for oid, name in items:
            process.stdin.write((oid + "\n").encode("ascii"))
            process.stdin.flush()
            _id, kind, byte_count = process.stdout.readline().split()
            n = int(byte_count)
            if kind != b"blob" or n >= 100 * 1024 * 1024:
                raise ValueError(f"File must be stored in smaller pieces {name}")
            raw = process.stdout.read(n)
            if len(raw) != n or process.stdout.read(1) != b"\n":
                raise OSError("Truncated Git object stream")
            total += n
            largest = max(largest, n)
            source = io.BytesIO(raw)
            if raw.startswith(b"\x1f\x8b"):
                with gzip.GzipFile(fileobj=source) as stream:
                    scan(stream, key, name)
            elif raw.startswith(b"PK\x03\x04"):
                with zipfile.ZipFile(source) as archive:
                    for member in archive.namelist():
                        with archive.open(member) as stream:
                            scan(stream, key, name)
            else:
                scan(source, key, name)
        process.stdin.close()
        if process.wait():
            raise ValueError("git cat-file failed")
    manifest = "data/aviation-edge/manifest.json"
    if manifest in names:
        files = json.loads(git("show", ":" + manifest))["files"]
        if any("data/aviation-edge/" + key not in names for key in files):
            raise ValueError("Missing a snapshot file in the Git index")
    print(f"{len(items):,} Git files checked, {total:,} bytes. Largest file {largest:,} bytes.")
    print(
        "Credential scan clean, including gzip/zip."
        + (" Local key checked." if key else " No local key available.")
    )


if __name__ == "__main__":
    try:
        check()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
