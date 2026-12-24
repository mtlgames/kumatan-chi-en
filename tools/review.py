"""review.py: run the review agent over pairs files or story chapters, several at a time.

  python -X utf8 tools/review.py batch work/review/b*.txt [--jobs 4]          -> FILE.report.md beside each pairs file
  python -X utf8 tools/review.py story work/qa/story/chapters/*.txt [--jobs 4] -> work/qa/story/reports/NAME.md

The agent can read no repo file it isn't given, so the brief, the glossary and the texts all go into the prompt. A report
newer than its input is kept, so an interrupted run goes on where it stopped. The agent is the one in docs/decisions.md;
REVIEW_AGENT overrides it."""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from glob import glob
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = os.environ.get("REVIEW_AGENT", "claude:claude-opus-5-6:high")
DOCS = {"batch": ("docs/reviewer-brief.md", "glossary.md", "docs/style-reference.md"),
        "story": ("docs/story-reviewer-brief.md", "docs/synopsis.md", "glossary.md", "docs/style-reference.md")}


def report_path(mode, text):
    return text.with_suffix(".report.md") if mode == "batch" else text.parents[1] / "reports" / (text.stem + ".md")


def review(mode, text):
    out = report_path(mode, text)
    if out.is_file() and out.stat().st_mtime > text.stat().st_mtime:
        return text, "kept"
    out.parent.mkdir(parents=True, exist_ok=True)
    prompt = "\n\n".join(f"===== {n} =====\n{(ROOT / n).read_text(encoding='utf-8')}" for n in DOCS[mode])
    prompt += f"\n\n===== {text.name} (review this) =====\n{text.read_text(encoding='utf-8')}"
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), AGENT, "--out",
                          str(out)], input=prompt, encoding="utf-8", capture_output=True, cwd=ROOT)
    if run.returncode:
        return text, "FAILED: " + (run.stderr or run.stdout)[-300:]
    body = out.read_text(encoding="utf-8")
    want = re.findall(r"## END - (\d+) entries", text.read_text(encoding="utf-8"))
    if want and want[-1] not in body:
        return text, f"WARNING: the report does not say it read all {want[-1]} entries"
    verdict = re.search(r"##+ Assessment\s*\n+(.+)", body)
    return text, verdict.group(1)[:150] if verdict else "WARNING: no assessment"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=DOCS)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    files = [Path(p).resolve() for f in a.files for p in sorted(glob(f))]
    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for text, state in pool.map(lambda f: review(a.mode, f), files):
            bad += state.startswith(("FAILED", "WARNING"))
            print(f"{text.stem}: {state}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
