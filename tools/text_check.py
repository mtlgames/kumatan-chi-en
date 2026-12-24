"""text_check.py: is the translation complete? Exits 0 only when all of these do, run side by side:

  batches.py check          every batch is translated and passes the text checks
  batches.py lint           the same checks on the whole of script/
  qa_gate.py check          every chapter has a current ok or fixed verdict of the story review (work/qa/story)
  tests/test_redraw.py      every picture of the survey in docs/re/graphics.md is redrawn, the movie has its captions"""
import concurrent.futures
import subprocess
import sys

from skill import SKILL
from check import ROOT

STORY = ROOT / "work" / "qa" / "story"
JOBS = {
    "batches": ["tools/batches.py", "check"],
    "lint": ["tools/batches.py", "lint"],
    "story review": [f"{SKILL}/scripts/qa_gate.py", "check", STORY / "manifest.tsv", STORY / "verdicts"],
    "pictures": ["-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", "tests/test_redraw.py"],
}


def run(args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    return r.returncode, r.stdout.strip()


def main():
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(len(JOBS)) as pool:
        for name, (code, out) in zip(JOBS, pool.map(run, JOBS.values())):
            bad += code != 0
            print(f"{'FAILED' if code else 'ok':6} {name}: {out if code else (out.splitlines() or [''])[-1]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
