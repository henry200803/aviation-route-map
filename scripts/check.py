"""Run the repository's offline Python tests and inexpensive data checks."""

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
CHECKS = [
    ("airport-details/update_faa.py", "--validate-only"),
    ("airport-details/foreign_approaches.py", "--check"),
    ("aircraft/observed.py", "--check"),
    ("observations/verify.py", None),
    ("observations/verify_estimates.py", None),
    ("anac/build.py", "--check"),
    ("bts/build.py", "--check"),
    ("carriers/build.py", "--check"),
    ("eurostat/build.py", "--check"),
    ("grades-asia/build.py", "--check"),
    ("grades-asia/indonesia.py", "--check"),
    ("us-grades/build.py", "--check"),
    ("us-grades/extra.py", "--check"),
    ("routes/build_network.py", "--check"),
    ("routes/build_br_through.py", "--check"),
    ("tpe/build.py", "--check"),
    ("tracks/build.py", "--check"),
    ("tw-schedules/build.py", "--check"),
    ("us-airlines/build.py", "--check"),
    ("us-airlines/build.py", "--historical", "--check"),
]


def main():
    jobs = []
    for directory in sorted({p.parent for p in SCRIPTS.glob("*/test*.py")}):
        jobs.append(
            (
                f"tests: {directory.name}",
                [sys.executable, "-m", "unittest", "discover", "-s", str(directory), "-p", "test*.py"],
            )
        )
    for script, *options in CHECKS:
        flags = [value for value in options if value]
        command = [sys.executable, str(SCRIPTS / script), *flags]
        if script == "routes/build_br_through.py":
            command = [sys.executable, "-m", "scripts.routes.build_br_through", *flags]
        jobs.append((f"check: {script} {' '.join(flags)}", command))
    failures = []
    start = time.monotonic()
    for name, command in jobs:
        print(f"\n== {name} ==", flush=True)
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            failures.append((name, result.returncode))
    print(
        f"\nCompleted {len(jobs)} jobs in {time.monotonic() - start:.1f}s; {len(failures)} failed.",
        flush=True,
    )
    for name, code in failures:
        print(f"  {name}: exit {code}")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
