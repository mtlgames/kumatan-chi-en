"""insert_check.py: is everything in the ROM, and only that? Exits 0 only when all of these hold:

  tools/check.py        all tests (tests/test_writes.py: nothing written outside the allowed places) and the text lint
  tools/text_check.py   the translation is complete and its story review is current
  docs/polish.md        every note is ticked"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from check import ROOT


def run(name):
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / name)], cwd=ROOT, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    return r.returncode, r.stdout.strip()


def main():
    bad = 0
    names = ["check.py", "text_check.py"]
    with ThreadPoolExecutor(len(names)) as pool:
        for name, (code, out) in zip(names, pool.map(run, names)):
            bad += code != 0
            print(f"== {name}: {'FAILED' if code else 'ok'}\n{out}")
    notes = [ln for ln in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines() if ln.startswith("- [")]
    still = [ln for ln in notes if not ln.startswith("- [x]")]
    print(f"== polish.md: {len(notes) - len(still)} of {len(notes)} notes ticked")
    print("\n".join(ln[:120] for ln in still[:10]))
    return 1 if bad or still or not notes else 0


if __name__ == "__main__":
    sys.exit(main())
