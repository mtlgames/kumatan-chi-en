"""setup_check.py: phase 0's check. Builds, then runs the skill's doctor.py (with the guard canary) and the boot smoke run.

The doctor and the smoke run share no files, so they run side by side. Exits non-zero if the build, any doctor line or
the smoke run fails."""
import concurrent.futures
import subprocess
import sys
import time
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
JOBS = {
    "doctor": [f"{SCRIPTS}/doctor.py", ".", "--guard"],
    "smoke": [f"{SCRIPTS}/emu.py", "build/kumatan-chi_en.nds", "--out", "work/qa/smoke",
              "--route", "tools/routes/boot.txt", "--smoke"],
}


def run(name):
    start = time.monotonic()
    r = subprocess.run([*PY, *JOBS[name]], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       encoding="utf-8", errors="replace")
    return name, r.returncode, time.monotonic() - start, r.stdout


def main():
    build = subprocess.run([*PY, "tools/build.py"], cwd=ROOT)
    if build.returncode:
        return build.returncode
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(len(JOBS)) as pool:
        for name, code, secs, out in pool.map(run, JOBS):
            bad += code != 0
            print(f"{out.rstrip()}\n== {name}: exit {code} in {secs:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
