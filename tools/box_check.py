"""box_check.py: phase 5's check. Proves in the running game that every kind of box holds what docs/boxes.tsv says.

    python -X utf8 tools/box_check.py [--jobs 8]     a minute on an idle machine; exits non-zero if anything below fails

1. Builds build/marker.nds (tools/marker.py: every text is its id, filled to the exact width of its box) and
   build/torture.nds (every one-byte sign in a speech bubble).
2. Runs all scenes of tools/debug/scenes.tsv on the marker build with the text log. Every scene must be reached, no
   Japanese text may turn up in a window, and each marker must have the width and lines of its box and lie inside its window.
3. Writes a shot of each kind of box, work/qa/shots/box_*.png, and of the signs, work/qa/shots/signs/.
4. Runs the skill's boxes.py: every text has a box, every box a shot. Then script.misfits(): the English fits."""
import argparse
import re
import string
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import engine
import marker
import script
from skill import SCRIPTS

ROOT = build.ROOT
OUT, SHOTS = ROOT / "work/qa/boxes", ROOT / "work/qa/shots"
PY = [sys.executable, "-X", "utf8"]
TYPED = 110  # frames after which a full box is typed out
# box: (scene that shows it, part of the two screens to show: x, y, w, h)
PROOF = {
    "bubble": ("ev_rabi_a01", (0, 192, 256, 90)), "title": ("ev_rabi_a01", (0, 60, 256, 80)), "shop": ("shop", (0, 0, 140, 100)),
    "price": ("shop_sell_photo", (40, 130, 216, 62)), "sign": ("options", (0, 0, 256, 160)), "popup": ("save", (0, 220, 256, 100)),
    "row": ("item_food", (0, 192, 256, 160)), "description": ("item_info", (20, 192, 236, 160)),
    "choice": ("profile",(0, 240, 256, 80)), "audio": ("options", (0, 240, 256, 80)),
    "caption": ("gallery_picture", (0, 240, 256, 110)), "owned": ("shop_info", (20, 210, 236, 110)), "news": ("touch", (0, 0, 256, 192)),
    "shout": ("show_crowd", (0, 0, 256, 192)), "credits": ("staff_roll", (0, 0, 256, 192)),
}
TORTURE = "eve_rabi_a01"


def tool(*cmd):
    r = subprocess.run([*PY, *map(str, cmd)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def torture():
    """Every one-byte sign, in lines a bubble can show: ["line[n]line", ...]."""
    lines, line = [], ""
    for ch in string.printable[:94] + "  " + "".join(engine.CODES):
        if ch in "[]":  # the brackets of [n]
            continue
        if engine.width(engine.encode(line + ch)) > 195:
            lines.append(line)
            line = ""
        line += ch
    lines.append(line)
    return ["[n]".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]


def texts(name):
    """[(frame, canvas width in px, x, width, lines, bytes)] of one scene's log."""
    out = []
    log = (OUT / "states/_run" / name / "log.txt").read_text(encoding="utf-8")
    for m in re.finditer(r"^TEXT (\d+) \d (\d+)x\d+ (\d+) (\d+)x\d+ (\d+) \S+ \d+ ([0-9a-f]+)$", log, re.M):
        frame, cells, x, w, lines = map(int, m.groups()[:5])
        out.append((frame, cells * 8, x, w, lines, bytes.fromhex(m[6])))
    return out


def measure(names, docs):
    """(problems, {box: (scene, frame) of its proof}, [counts])."""
    limits, ids = script.boxes(), {}
    for doc in docs.values():
        for e in doc["entries"]:
            if e.get("box") and e.get("kind") != "piece":
                raw = marker.marker(e, limits[e["box"]])
                ids.setdefault(raw.replace(b"%s", b""), (e["id"], set()))[1].add(e["box"])
    bad, proof, seen = [], {}, {}
    for name in names:
        for frame, canvas, x, w, lines, raw in texts(name):
            shown = engine.decode(raw)
            if re.search(r"[ぁ-んァ-ヶ一-龠]", shown):
                bad.append(f"{name}: Japanese on screen: {shown!r}")
            if x + w > canvas:
                bad.append(f"{name}: {shown!r} is {w} px at x {x}, its window only {canvas}")
            if raw not in ids:
                if name == PROOF["price"][0] and lines == 2 and engine.encode("208CFC0") in raw:  # pieces around a number
                    proof["price"] = name, frame
                continue
            ident, boxes = ids[raw]
            for box in boxes:
                seen.setdefault(box, set()).add(ident)
                if name == PROOF[box][0]:
                    proof.setdefault(box, (name, frame))
            if not any((w, lines) == (limits[b]["px"], limits[b]["lines"]) for b in boxes):
                bad.append(f"{name}: {ident} measures {w} px, {lines} lines, not as {' or '.join(sorted(boxes))}")
    bad += [f"{b}: no text of this box on screen in {PROOF[b][0]}" for b in limits if b not in proof]
    return bad, proof, {b: len(s) for b, s in seen.items()}


def table(docs, path):
    """The list of texts boxes.py reads."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for doc in docs.values():
            for e in doc["entries"]:
                if e.get("kind") != "not text" and e["id"] != "banner":  # the DS menu's own box, checked by the banner's codec
                    f.write("\t".join([e["id"], e.get("box", "?"), e["jp"].replace("[n]", "\\n"), e["en"].replace("[n]", "\\n")]) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=8, help="emulators at once; other projects' runs may share the machine")
    jobs = ap.parse_args().jobs
    start, bad, docs = time.monotonic(), [], script.load()
    OUT.mkdir(parents=True, exist_ok=True)
    (SHOTS / "signs").mkdir(parents=True, exist_ok=True)

    signs = torture()
    sets = [x for i, t in enumerate(signs, 1) for x in ("--set", f"{TORTURE}:{i}={t}")]
    with ThreadPoolExecutor(2) as ex:
        for code, out in ex.map(lambda c: tool("tools/marker.py", "--out", *c), [("build/marker.nds",), ("build/torture.nds", *sets)]):
            print(out.strip())
            if code:
                return 1
    with ThreadPoolExecutor(2) as ex:
        scenes = ex.submit(tool, f"{SCRIPTS}/scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", "build/marker.nds",
                           "--warp", "tools/debug/warp.lua", "--out", OUT / "states", "--jobs", jobs, "--var", "TEXTLOG=1",
                           "--var", f"TEXTSHOT={TYPED}")
        views = ex.submit(tool, "tools/view.py", "--rom", "build/torture.nds", "--out", SHOTS / "signs", f"{TORTURE}:1-{len(signs)}")
        for name, job in (("scenes", scenes), ("signs", views)):
            code, out = job.result()
            print(f"{name}: {out.strip().splitlines()[-1]}")
            if code:
                bad.append(f"{name}: exit {code}\n{out[-1500:]}")

    names = [ln.split("\t")[0] for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
             if ln and not ln.startswith("#")]
    problems, proof, seen = measure(names, docs)
    bad += problems
    print("different texts seen per box:", " ".join(f"{b}={n}" for b, n in seen.items()))

    def crop(box):
        name, frame = proof[box]
        run = OUT / "states/_run" / name
        shot = run / f"t{frame}.png"
        x, y, w, h = PROOF[box][1]
        out = SHOTS / f"box_{box}.png"
        out.unlink(missing_ok=True)
        code, text = tool(f"{SCRIPTS}/sheet.py", shot if shot.is_file() else run / "final.png", "--crop", f"{x},{y},{w},{h}",
                          "--zoom", 3, "--cols", 1, "--out", out)
        return f"{box}: no shot: {text[-300:]}" if code else ""
    with ThreadPoolExecutor(6) as ex:
        bad += filter(None, ex.map(crop, proof))
    table(docs, OUT / "texts.tsv")
    code, out = tool(f"{SCRIPTS}/boxes.py", OUT / "texts.tsv", script.BOXES, "--root", ".")
    print(out.strip()[-1500:])
    if code:
        bad.append(f"boxes.py: exit {code}")
    bad += [f"{i}: {why}" for i, why in script.misfits(docs)]
    print("\n".join(bad))
    print(f"{len(bad)} problems, {time.monotonic() - start:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
