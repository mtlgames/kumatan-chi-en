"""debug_check.py: phase 2's check. Builds, then regenerates every scene of tools/debug/scenes.tsv from a cold boot
(states and proof shots in work/states/scenes/) and shows one string of each kind in the string viewer.

    python -X utf8 tools/debug_check.py [--jobs 6]

Exits non-zero if the build, any scene or any string fails."""
import argparse
import subprocess
import sys
import time

import build
from skill import SCRIPTS

PY = [sys.executable, "-X", "utf8"]
IMAGE = "build/kumatan-chi_en.nds"
# a title, a two-line and a three-line bubble, narration, the shop, a bath comment, arm9 texts
STRINGS = ["eve_rabi_a01:0-6", "eve_prol_a01:0-6", "eve_sumo_c01:0-3", "eve_furo_a01:0-6",
           "arm9:0208EE88", "arm9:020952A8", "arm9:020972CC"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=6)
    jobs = ap.parse_args().jobs
    steps = {
        "build": ["tools/build.py"],
        "viewer": ["tools/view.py", "--rom", IMAGE, "--out", "work/qa/view_check", "--jobs", "2", *STRINGS],
        "scenes": [f"{SCRIPTS}/scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", IMAGE,
                   "--warp", "tools/debug/warp.lua", "--out", "work/states/scenes", "--jobs", str(jobs)],
    }
    bad = []
    for name, cmd in steps.items():
        start = time.monotonic()
        code = subprocess.run([*PY, *cmd], cwd=build.ROOT).returncode
        print(f"== {name}: exit {code} in {time.monotonic() - start:.0f} s", flush=True)
        if code:
            bad.append(name)
            if name == "build":
                break
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
