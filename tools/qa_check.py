"""qa_check.py: phase 8's gate. Exits 0 only when all of these hold for the build as it is now:

  build            build/kumatan-chi_en.nds is what the sources make
  tour.py          every scene and flow plays, shows its texts and has a sheet; every text was shown in a bubble (runs
                   whose inputs are the same as last time are not repeated)
  smoke            a cold boot reaches the file screen
  qa_gate.py       every sheet has a current ok or fixed from a reviewer, docs/polish.md is ticked
  textcover.py     every text was on screen, or docs/text_unshown.tsv says why not
  centre.py        the centred boxes are centred, measured

    python -X utf8 tools/qa_check.py [--jobs 8]
    python -X utf8 tools/qa_check.py --todo      build, tour, then the reviewers' work lists: work/qa/chunks/ (next: vqa.py)"""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import build
from skill import SCRIPTS

ROOT = build.ROOT
ROM = build.OUT.relative_to(ROOT).as_posix()
MANIFEST, VERDICTS = "work/qa/manifest.tsv", "work/qa/verdicts"


def run(*cmd):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--todo", action="store_true")
    a = ap.parse_args()
    start, bad = time.monotonic(), []

    def step(name, *cmd):
        code, out = run(*cmd)
        print(f"== {name}: {f'FAILED ({code})' if code else 'ok'}\n{out[-1500:]}", flush=True)
        if code:
            bad.append(name)
        return code
    if step("build", "tools/build.py"):
        return 1
    step("tour.py", "tools/tour.py", "--jobs", a.jobs)
    step("manifest", f"{SCRIPTS}/qa_gate.py", "init", MANIFEST, "work/qa/tour", "--glob", "*.png", "--build", ROM)
    if a.todo:
        step("todo", f"{SCRIPTS}/qa_gate.py", "todo", MANIFEST, VERDICTS, "--out-dir", "work/qa/chunks", "--size", 40)
        return 1 if bad else 0
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda c: step(*c), [
            ("smoke", f"{SCRIPTS}/emu.py", ROM, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"),
            ("qa_gate.py", f"{SCRIPTS}/qa_gate.py", "check", MANIFEST, VERDICTS, "--polish", "docs/polish.md"),
            ("textcover.py", f"{SCRIPTS}/textcover.py", "work/qa/cover", "work/qa/strings.tsv", "--waive", "docs/text_unshown.tsv"),
            ("centre.py", "tools/centre.py")]))
    print(f"{'FAILED: ' + ', '.join(bad) if bad else 'all passed'}, {time.monotonic() - start:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
