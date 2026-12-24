"""marker.py: test builds that show where each text lands and whether a full box holds.

    python -X utf8 tools/marker.py --out build/marker.nds                 every text replaced by its id, box filled
    python -X utf8 tools/marker.py --out build/japanese.nds --plain       the Japanese text on the English engine
    python -X utf8 tools/marker.py --out build/ids.nds --ids              every text is only its id (for textlog.lua)
    python -X utf8 tools/marker.py --out build/x.nds --set "eve_rabi_a01:1=Two[n]lines"   the real build, some lines set

A marker is the id without its fixed part (eve_, arm9:0) and filler up to exactly the box's width on every line the box
has (script.boxes()), so a clipped last letter shows. Boxes too narrow for the id get the filler only."""
import argparse
import sys
from pathlib import Path

import build
import engine
import script

FILLER = "The quick brown fox jumps over the lazy dog and runs away from it "


def short(entry):
    """The id without its fixed part, and the %s or %1 the game fills in."""
    code = next((c for c in ("%s", "%1") if c in entry["jp"]), "")
    return entry["id"].removeprefix("arm9:0").removeprefix("eve_") + code


def fill(start, px):
    """start plus filler, exactly px wide where that is possible (the last px as blanks, then an I)."""
    def w(t):
        return engine.width(engine.encode(t))
    line, left = start, px - w("I") - w(start)
    for ch in (" " + FILLER * 3) if start else FILLER * 3:
        step = engine.advances()[ord(ch)]
        if step > left:
            break
        line, left = line + ch, left - step
    return line, left


def marker(entry, box):
    """The bytes of an entry's marker. Every line ends in an I that touches the limit."""
    ident = short(entry)
    if entry.get("kind") == "piece":  # joined with another piece and a number of up to 6 digits: a third of the line each
        line, _ = fill(ident, box["px"] // 3)
        jp = entry["jp"]
        return engine.encode("[n]" * jp.startswith("[n]") + line + "[n]" * jp.endswith("[n]"))
    out = []
    for n in range(box["lines"]):
        start = ident if n == 0 else f"{n + 1}"
        if engine.width(engine.encode(start + " I")) > box["px"]:
            start = ""
        line, rest = fill(start, box["px"])
        out.append(engine.encode(line) + engine.pad(rest) + b"I")
    return b"\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--ids", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="ID=TEXT")
    a = ap.parse_args()
    docs = script.load()
    entries = {e["id"]: e for doc in docs.values() for e in doc["entries"]}
    raw = {}
    if a.set:
        for s in a.set:
            ident, _, text = s.partition("=")
            entries[ident]["en"] = text
    elif a.ids:
        raw = {i: engine.encode(short(e)) for i, e in entries.items() if e.get("box")}
    elif not a.plain:
        boxes = script.boxes()
        raw = {i: marker(e, boxes[e["box"]]) for i, e in entries.items() if e.get("box")}
    data = build.build(build.ROM.read_bytes(), script.editor(docs, english=True, raw=raw), english=True)
    if not a.out.is_file() or a.out.read_bytes() != data:  # a freshly written image boots slower, see build.py
        a.out.write_bytes(data)
    print(f"{a.out}: {len(raw)} markers, {len(a.set)} lines set")
    return 0


if __name__ == "__main__":
    sys.exit(main())
