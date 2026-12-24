"""check.py: the repo's one-command check (tests + lint). The pre-commit hook runs it; exit non-zero fails the commit.

Runs each file of tests/ in its own pytest process, up to 4 at a time (tests that need the ROM skip when rom/ is
absent), so test files must not write to the same paths. Keep the whole run under a minute."""
import concurrent.futures
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKERS = min(4, max(1, (os.cpu_count() or 2) // 2))  # each test may hold a 64 MB image twice: don't use every core


def run(path):
    # --tb=short: the long form prints each argument, which takes 15 s for a ROM object
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", str(path)],
                       cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return path.name, r.returncode, r.stdout


def lint():
    """The English of script/: every entry filled, codes kept, glossary, and the room of its box."""
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "batches.py"), "lint"], cwd=ROOT,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    return r.returncode, r.stdout


def main():
    files = sorted((ROOT / "tests").glob("test_*.py"))
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        text = pool.submit(lint)
        for name, code, out in pool.map(run, files):
            bad += code != 0
            print(out if code else f"{name}: {out.strip().splitlines()[-1]}")
        code, out = text.result()
    print(out if code else f"script/: {out.strip().splitlines()[-1]}")
    print(f"{len(files) - bad} of {len(files)} test files passed" + ("; the text lint FAILED" if code else ""))
    return 1 if bad or code or not files else 0


if __name__ == "__main__":
    sys.exit(main())
