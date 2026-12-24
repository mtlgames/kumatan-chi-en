"""findings.py: the findings of review reports as a table, and as a fix file for `batches.py fix`.

  python -X utf8 tools/findings.py list REPORT.. [--min important|minor]      severity, id, JP, English now, suggestion, note
  python -X utf8 tools/findings.py fix OUT.tsv REPORT.. [--min ...] [--hand FILE] [--skip ID ..]   id<TAB>suggestion for each finding
                                                          whose text passes every check; the others are printed

A report line is `- id - JP gist - problem - `suggested EN``. A finding for several ids or without a usable suggestion is
printed for a hand-made fix."""
import re
import sys
from glob import glob
from pathlib import Path

import batches

ORDER = ("critical", "important", "minor")
ID = re.compile(r"(?:arm9:[0-9A-F]{8}|eve_\w+?:\d+|banner:\d+)")


def repeats(rows, entries):
    """rows, and the same new English for every other text that has the same Japanese and the same English now."""
    same = {}
    for k, e in entries.items():
        same.setdefault((e["jp"], e.get("en", "")), []).append(k)
    out = dict(rows)
    for k, new in rows.items():
        for other in same[entries[k]["jp"], entries[k].get("en", "")]:
            out.setdefault(other, new)
    return out


def findings(path, known):
    """[(severity, [ids], suggestion or "", line)]"""
    out, level, family = [], None, None
    tails = {k.split(":")[-1]: k for k in known if k.startswith("arm9:")}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        head = re.match(r"#+\s*\**(Critical|Important|Minor|Assessment)", line, re.I)
        if head:
            level = head.group(1).lower()
            continue
        if level not in ORDER or not re.match(r"\s*(?:[-*]|\d+\.)\s", line):
            continue
        front = line.strip()[:160].split(" - ")[0]
        ids = ID.findall(front)
        for bare in re.findall(r"(?<![:\w])0[0-9A-F]{7}\b", front):
            ids += [tails[bare]] if bare in tails else []
        for n in re.findall(r"(?<=[,/])\s*`?:?(\d{1,3})\b(?!\w)", front):  # "eve_x_a01:3, 5"
            if ids and ids[-1].startswith("eve_") and f"{ids[-1].split(':')[0]}:{n}" in known:
                ids.append(f"{ids[-1].split(':')[0]}:{n}")
        ids = [i for i in dict.fromkeys(ids) if i in known]
        quoted = re.findall(r"`([^`]+)`", line)
        quoted = [q for q in quoted if not ID.fullmatch(q.strip()) and not re.fullmatch(r"[\w:, -]*\d+", q)]
        out.append((level, ids, quoted[-1].strip() if quoted else "", line.strip()))
    return out


def main():
    args = sys.argv[1:]
    low = args[args.index("--min") + 1] if "--min" in args else "minor"
    skip = set(args[args.index("--skip") + 1:]) if "--skip" in args else set()  # last on the line
    files = [a for a in args[1:] if a.endswith(".md")]
    files = [f for a in files for f in sorted(glob(a))]
    entries = {batches.entry_key(e): e for _, _, es in batches.docs() for e in es}
    terms = batches.glossary()
    rows, hand = {}, []
    for f in files:
        for level, ids, new, line in findings(f, entries):
            if ORDER.index(level) > ORDER.index(low) or set(ids) & skip:
                continue
            if args[0] == "list":
                e = entries[ids[0]] if ids else {"jp": "?", "en": "?"}
                print(f"{level[0].upper()} {' '.join(ids)} | {e['jp']} | {e.get('en', '')}\n    {line[2:]}")
            elif not new or len({entries[i]["jp"] for i in ids}) != 1:  # one text in several scenes: repeats() does the rest
                hand.append((level, line, "several ids" if ids else "no id or suggestion"))
            else:
                bad = batches.problems(entries[ids[0]], new, terms)
                if bad:
                    hand.append((level, line, "; ".join(map(str, bad))))
                elif new != entries[ids[0]].get("en"):
                    rows.setdefault(ids[0], new)
    if args[0] == "fix":
        if "--hand" in args:  # my own id<TAB>English rows; they win over the suggestions
            for line in Path(args[args.index("--hand") + 1]).read_text(encoding="utf-8").splitlines():
                k, new = line.split("\t")
                rows[k] = new
        rows = repeats(rows, entries)
        out = Path(args[1])
        out.write_text("".join(f"{k}\t{v}\n" for k, v in rows.items()), encoding="utf-8", newline="\n")
        for level, line, why in hand:
            print(f"{level[0].upper()} {line[2:]}\n    => {why}")
        print(f"{len(rows)} fixes to {out}, {len(hand)} for hand")
    return 0


if __name__ == "__main__":
    sys.exit(main())
