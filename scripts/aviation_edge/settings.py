"""Local API settings. Only explicit collection commands read credentials."""

import os
import re
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = "https://aviation-edge.com/v2/public/flightsHistory"
DAY = timedelta(days=1)
MAX_BYTES = 100_000_000


def station_file(code: str) -> str:
    """Keep Git checkouts portable when an airport has a Windows device name."""
    if not re.fullmatch("[A-Z]{3}", code):
        raise ValueError("Expected a three-letter IATA station code")
    prefix = "IATA-" if code in {"AUX", "CON", "PRN", "NUL"} else ""
    return f"{prefix}{code}.json.gz"


def credential():
    value = os.environ.get("AVIATION_EDGE_API_KEY", "").strip()
    local = ROOT / ".env.local"
    if not value and local.is_file():
        for line in local.read_text(encoding="utf-8-sig").splitlines():
            if line.partition("=")[0].strip() == "AVIATION_EDGE_API_KEY":
                value = line.partition("=")[2].strip().strip("'\"")
                break
    if not re.fullmatch("[A-Za-z0-9_.-]{6,200}", value):
        raise ValueError("Set AVIATION_EDGE_API_KEY in the environment or .env.local.")
    return value
