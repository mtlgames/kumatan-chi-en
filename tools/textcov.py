"""Names the texts a human QA session showed: tools/debug/playlog.lua's lines -> the keys of work/qa/strings.tsv.

    humanqa.py play build/kumatan-chi_en.nds --strings work/qa/strings.tsv \
        --hook tools/debug/playlog.lua --text-convert tools/textcov.py:convert

Texts are matched by their bytes in build/kumatan-chi_en.nds, so while someone plays that build, put fixes in another file
(tools/build.py build/fix.nds). strings.tsv comes from tools/tour.py.
"""
import re

import build
import script
import tour
import view

SHOWN = re.compile(r"^SHOWN \d ([0-9a-f]+)", re.M)


class Names:
    """Finds the ids of a text: the same bytes, else with any player name in it, else pieces of a joined line."""
    def __init__(self, table, pieces):
        self.exact, self.named, self.known = {}, [], {}
        for i, s in table:
            self.exact.setdefault(s, set()).add(i)
            if b"%1" in s and len(s.replace(b"%1", b"").strip()) > 2:
                self.named.append((i, re.compile(b".{1,16}?".join(map(re.escape, s.split(b"%1"))), re.S)))
        self.pieces = [(i, s.strip(b"\n")) for i, s in pieces]

    def of(self, text):
        if text not in self.known:
            self.known[text] = (self.exact.get(text) or {i for i, r in self.named if r.fullmatch(text)}
                                or {i for i, s in self.pieces if s in text})
        return self.known[text]


def names(rom=build.OUT):
    entries = [e for doc in script.load().values() for e in doc["entries"]]
    kind = {e["id"]: e.get("kind") for e in entries}
    src = view.Strings(rom)
    events = {i.split(":")[0] for i in kind if ":" in i and not i.startswith("arm9")}
    table = [x for n in sorted(events) for x in src.resolve(f"{n}:0-999")] + src.resolve("arm9:")
    return Names(table, [x for x in table if kind.get(x[0]) == "piece" and x[1].strip()])


def convert(in_dir, out_dir):
    """Every log.txt under in_dir becomes out_dir/<its folder>/log.txt with TEXT lines."""
    find = names()
    for log in in_dir.rglob("log.txt"):
        texts = {bytes.fromhex(h) for h in SHOWN.findall(log.read_text(encoding="utf-8", errors="replace"))}
        ids = set().union(*(find.of(t) for t in texts))
        out = out_dir / log.parent.name
        out.mkdir(parents=True, exist_ok=True)
        (out / "log.txt").write_text("".join(f"TEXT {tour.code(i)}\n" for i in sorted(ids)), encoding="utf-8", newline="\n")
