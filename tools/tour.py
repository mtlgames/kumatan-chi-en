"""tour.py: phase 8's pictures. Plays every scene and flow, shows every text, and makes contact sheets for the reviewers.

    python -X utf8 tools/tour.py [NAME..] [--rom build/kumatan-chi_en.nds] [--jobs 8] [--no-text] [--force]

1. Runs tools/debug/scenes.tsv and flows.tsv on the build and on the original, each from a cold boot. A run whose inputs
   (ROM, debug scripts, its own scene) are the same as last time is skipped. A flow must show the texts it names.
2. Shows every text in the game's bubble (tools/view.py), so the box, the breaks and the letters of all of them are seen.
3. Writes the sheets: work/qa/tour/NAME.png, NAME_2.png.. (4 moments, English and original side by side; not halved, so
   give them to vqa.py without --jp) and work/qa/tour/text/GROUP_NNN.png (30 texts each, in the order of script/).
4. Writes which texts were on screen: work/qa/cover/NAME/log.txt and work/qa/strings.tsv for the skill's textcover.py.

Exits non-zero when a run fails, a scene's proof does not hold or a flow misses a text. tools/qa_check.py is the gate."""
import argparse
import hashlib
import re
import shutil
import sys
import time
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

import build
import engine
import script
import view
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import pool  # noqa: E402

ROOT = build.ROOT
QA, DEBUG = ROOT / "work/qa", ROOT / "tools/debug"
TOUR, COVER, STRINGS = QA / "tour", QA / "cover", QA / "strings.tsv"
SAVE = ROOT / "work/saves/base.dsv"          # made by the scene save_quit on our build; the original loads it too
FLAG = ["--var", "SCENE_FLAG=0x0208A3A7", "--var", "SCENE_VAL=1"]
TYPED, EVERY = 110, 20                       # frames until a text is typed out; frames between the shots of a flow
STILL, NEW = 0.0015, 0.0025                  # part of the dark pixels that differ: less = a still picture, more = a new one
CROPS = {  # by view.py's stage: texts on a sheet and in a row (wider pictures than 1500 are shrunk), and where the box is
    "bubble": (30, 3, 10, 206, 230, 268), "shop": (24, 4, 0, 0, 140, 96),
    "sign": (24, 3, 10, 40, 246, 150), "description": (30, 3, 26, 252, 230, 322)}
NAME = b"\x82\x76" * 6                       # the player's name in every warp


def rows(path):
    return [ln.split("\t") for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]


def jobs():
    """{name: {frames, flow, needs: [ids], opts}} of all scenes and flows."""
    out = {r[0]: {"frames": int(r[2]), "flow": False, "needs": [], "opts": ""} for r in rows(DEBUG / "scenes.tsv")}
    for name, frames, opts, needs in rows(DEBUG / "flows.tsv"):
        out[name] = {"frames": int(frames), "flow": True, "needs": needs.replace("-", " ").split(), "opts": opts}
    return out


def scene_source(name):
    """The lines of scenes.lua that a scene depends on: its own, and all that stands before the table."""
    text = (DEBUG / "scenes.lua").read_text(encoding="utf-8")
    head, _, table = text.partition("local scenes = {")
    table, _, rest = table.partition("\n}\n")
    helpers, _, more = rest.partition("local more = {")
    for before, part in ((head, table), (head + helpers, more)):
        if m := re.search(rf"^  (\w+ = SHOP[^\n]*)?{name} =.*?(?=^  \w+ = |^  --|^}}|\Z)", part, re.M | re.S):
            return before + m[0]
    return head if name.startswith("ev_") else text


class Runner:
    def __init__(self, rom, out, spec):
        self.rom, self.out, self.spec = Path(rom), out, spec
        self.sha = hashlib.sha1(self.rom.read_bytes()).hexdigest()
        self.lua = b"".join((DEBUG / f"{n}.lua").read_bytes() for n in ("warp", "lib", "textlog", "news"))

    def cmd(self, name):
        s, opts = self.spec[name], self.spec[name]["opts"].split()
        scene = next((o[6:] for o in opts if o.startswith("scene=")), name)
        cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(self.rom), "--out", str(self.out / name), "--frames", str(s["frames"]),
               "--script", "tools/debug/warp.lua", "--script", "tools/debug/textlog.lua", "--var", f"SCENE='{scene}'"]
        part = next((o[5:] for o in opts if o.startswith("news=")), "")
        if part:
            return cmd + ["--script", "tools/debug/news.lua", "--var", f"PART={part}"]
        look = [f"{k.upper()}={v}" for k, _, v in (o.partition("=") for o in opts) if k in ("day", "scenery")]
        if look:
            cmd += ["--script", "tools/debug/daytime.lua", *(x for v in look for x in ("--var", v))]
            return cmd + ["--shot-every", str(EVERY)]  # no FLAG, which ends the run once the scene stands
        if "save" in opts:
            cmd += ["--sav", str(SAVE)]
        return cmd + FLAG + (["--shot-every", str(EVERY)] if s["flow"] and "texts" not in opts else ["--var", f"TEXTSHOT={TYPED}"])

    def key(self, name):
        scene = next((o[6:] for o in self.spec[name]["opts"].split() if o.startswith("scene=")), name)
        save = SAVE.read_bytes() if "save" in self.spec[name]["opts"].split() else b""
        if "day=" in self.spec[name]["opts"]:
            save += (DEBUG / "daytime.lua").read_bytes()
        parts = [self.sha.encode(), self.lua, scene_source(scene).encode(), " ".join(self.cmd(name)[7:]).encode(), save]  # from --frames on
        return hashlib.sha1(b"\0".join(parts)).hexdigest()

    def run(self, name):
        shutil.rmtree(self.out / name, ignore_errors=True)
        (self.out / name).mkdir(parents=True)
        return pool.run_cmd(self.cmd(name), self.out / name / "run.txt", 1500)

    def all(self, names, workers, force):
        done = pool.run_pool(names, self.run, workers, (lambda n: "force" + str(time.time())) if force else self.key,
                             lambda n: self.out / n / "done", cost=lambda n: self.spec[n]["frames"])
        return [f"{self.out.name}/{n}: {r}" for n, r in done.items() if r.startswith("FAIL")]


def shown(run):
    """The bytes of every text a run had in a window."""
    log = (run / "log.txt").read_text(encoding="utf-8", errors="replace")
    return [bytes.fromhex(h) for h in re.findall(r"^TEXT \d+ \d \d+x\d+ .* ([0-9a-f]+)$", log, re.M)]


def ids_of(texts, table, pieces):
    """The ids whose text is in texts: as it is, with the player's name in it, or as a piece of a joined line."""
    texts = set(texts)
    out = {i for i, s in table if s in texts or b"%1" in s and s.replace(b"%1", NAME) in texts}
    return out | {i for i, s in pieces if any(s.strip(b"\n") in t for t in texts)}


def code(ident):
    return f"{zlib.crc32(ident.encode()):08X}"


# ---- pictures ----

def load(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def ink(pic):
    """Text, frames and banners: the dark pixels. The patterns behind the menus scroll, but are light all over."""
    return pic[..., 1] < 125


def differs(a, b):
    return (a != b).mean()


def frames(run, flow):
    """The shots worth a look: of a flow every still picture that differs from the one before; else one for each text."""
    if not flow:
        paths = sorted(run.glob("[tn]*.png"), key=lambda p: int(p.stem[1:])) + [run / "final.png"]
        if any(p.stem[0] == "n" for p in paths):  # news.lua: one shot a line
            return [p for p in paths if p.stem[0] == "n"]
    else:
        paths = sorted(run.glob("f*.png"), key=lambda p: int(p.stem[1:]) if p.stem[1:].isdigit() else 10 ** 9)
        paths = [p for p in paths if p.stem[1:].isdigit()]
    out, kept, pics = [], [], [ink(load(p)) for p in paths]
    for i, (p, pic) in enumerate(zip(paths, pics)):
        if pic.mean() < 0.005:  # the empty page between two screens
            continue
        if flow and i + 1 < len(pics) and differs(pic, pics[i + 1]) > STILL:
            continue
        if all(differs(pic, old) > (NEW if flow else 0) for old in kept):
            out.append(p)
            kept.append(pic)
        elif flow and differs(pic, kept[-1]) <= NEW and pic.mean() > kept[-1].mean():  # the same screen, more typed out
            out[-1], kept[-1] = p, pic
    return out


def number(p):
    return int(p.stem[1:]) if p.stem[1:].isdigit() else 10 ** 9


def twins(run, chosen):
    """The original's shots for the same moments."""
    by = {}
    for p in run.glob("*.png"):
        by.setdefault(p.stem[0] if p.stem != "final" else "final", []).append(p)
    out = []
    for p in chosen:
        kind = p.stem[0] if p.stem != "final" else "final"
        out.append(min(by.get(kind) or [run / "final.png"], key=lambda q: abs(number(q) - number(p))))
    return out


def sheet(pics, path, cols, zoom=1):
    h, w = max(p.shape[0] for p in pics), max(p.shape[1] for p in pics)
    n = (len(pics) + cols - 1) // cols
    page = np.zeros((n * (h + 2), cols * (w + 2), 3), np.uint8)
    page[:] = (60, 0, 60)
    for i, p in enumerate(pics):
        y, x = i // cols * (h + 2), i % cols * (w + 2)
        page[y:y + p.shape[0], x:x + p.shape[1]] = p
    im = Image.fromarray(page)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.resize((im.width * zoom, im.height * zoom), Image.NEAREST).save(path)


def scene_sheets(name, spec, en, jp):
    """NAME.png, NAME_2.png.. of 4 moments each, the original's frame right of the English one, in the game's own pixels."""
    step = next((int(o[5:]) for o in spec["opts"].split() if o.startswith("each=")), 0)
    chosen = ([p for f in range(5 * step, spec["frames"], step) if (p := en.out / name / f"f{f:06}.png").is_file()] if step else
              frames(en.out / name, spec["flow"] and "texts" not in spec["opts"].split() and "news=" not in spec["opts"]))
    pairs = list(zip(chosen, twins(jp.out / name, chosen)))
    for old in [*TOUR.glob(f"{name}.png"), *TOUR.glob(f"{name}_[0-9]*.png")]:
        if re.fullmatch(rf"{name}(_\d+)?", old.stem):
            old.unlink()
    top, cols, zoom = (192, 2, 2) if "scenery=" in spec["opts"] else (0, 4, 1)
    for k in range(0, len(pairs), 4):
        file = f"{name}_{k // 4 + 1}.png" if k else f"{name}.png"
        sheet([load(p)[top:] for pair in pairs[k:k + 4] for p in pair], TOUR / file, cols, zoom)
    return len(pairs)


def text_sheets(out, order):
    """The texts of view.py's shots on pages, by group; order: [(group, id)]. Returns the ids that were shown."""
    index = {r[0]: r[1] for r in rows(out / "index.tsv")}
    shutil.rmtree(TOUR / "text", ignore_errors=True)
    groups, done = {}, set()
    for group, ident in order:
        shot = index.get(ident, "-")
        if shot != "-" and shot not in done:
            done.add(shot)
            groups.setdefault(group, []).append((ident, shot))
    listing = []
    for group, items in groups.items():
        for stage, (size, across, x0, y0, x1, y1) in CROPS.items():
            part = [x for x in items if x[1].split("/")[0][4:] == view.STAGES[stage].letter]
            for k in range(0, len(part), size):
                file = f"{group}{'' if stage == 'bubble' or group == 'sumo' else '_' + stage}_{k // size + 1:03}"
                sheet([load(out / s)[y0:y1, x0:x1] for _, s in part[k:k + size]], TOUR / "text" / f"{file}.png", across, 2)
                listing += [f"text/{file}\t{n + 1}\t{i}\n" for n, (i, _) in enumerate(part[k:k + size])]
    (QA / "text_sheets.tsv").write_text("# sheet, tile (row by row), id\n" + "".join(listing), encoding="utf-8", newline="\n")
    return {i for i, shot in index.items() if shot != "-"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="only these scenes and flows")
    ap.add_argument("--rom", default=str(build.OUT))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--no-text", action="store_true", help="leave out part 2, the string viewer")
    ap.add_argument("--force", action="store_true", help="run again what has not changed too")
    a = ap.parse_args()
    start, spec, bad = time.monotonic(), jobs(), []
    names = a.names or list(spec)
    if unknown := [n for n in names if n not in spec]:
        sys.exit(f"no such scene: {' '.join(unknown)}")
    en, jp = Runner(a.rom, QA / "run", spec), Runner(build.ROM, QA / "run_jp", spec)
    if not SAVE.is_file():
        bad += en.all(["save_quit"], 1, False)
        SAVE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(next((QA / "run/save_quit").glob("*.dsv")), SAVE)
    bad += en.all(names, a.jobs, a.force)
    bad += jp.all(names, a.jobs, a.force)

    docs = script.load()
    group = {e["id"]: path for path, doc in docs.items() for e in doc["entries"]}
    kind = {e["id"]: e.get("kind") for doc in docs.values() for e in doc["entries"]}
    order = [("events/" + p.split("/")[1].split("_")[1] if p.startswith("events") else p[5:-5], e["id"])
             for p, doc in docs.items() if p != "banner.json" for e in doc["entries"]]
    order = [(g.split("/")[-1], i) for g, i in order]
    src = view.Strings(a.rom)
    table = [x for n in {i.split(":")[0] for i in group if ":" in i and not i.startswith("arm9")} for x in src.resolve(f"{n}:0-999")]
    table += src.resolve("arm9:")
    pieces = [x for x in table if kind.get(x[0]) == "piece" and x[1].strip()]
    codes = {code(i): i for i, _ in table}
    if len(codes) != len(table):
        sys.exit("two ids with one crc32: change code()")
    STRINGS.write_text("".join(f"{i}\t{code(i)}\n" for i, _ in table), encoding="utf-8", newline="\n")

    def cover(name, ids):
        (COVER / name).mkdir(parents=True, exist_ok=True)
        (COVER / name / "log.txt").write_text("".join(f"TEXT {code(i)}\n" for i in sorted(ids)), encoding="utf-8", newline="\n")
    text = {i: s for i, s in table}
    for n in names:
        run = en.out / n
        if not (run / "done").is_file():
            continue
        ids = ids_of(shown(run), table, pieces)
        cover(n, ids)
        if missing := [i for i in spec[n]["needs"] if i not in ids]:
            bad.append(f"{n}: never showed " + ", ".join(f"{i} {engine.decode(text[i])!r}" for i in missing))
        if not spec[n]["flow"] and "SCENE_OK" not in (run / "log.txt").read_text(encoding="utf-8").split("SCENE_FAIL")[-1]:
            bad.append(f"{n}: the scene's proof does not hold")
        if not scene_sheets(n, spec[n], en, jp):
            bad.append(f"{n}: no frame for a sheet")

    if not a.no_text and not a.names:
        out = QA / "view"
        fams = sorted({p.split("_")[1] for p in docs if p.startswith("events/")})
        r = pool.run_cmd([sys.executable, "-X", "utf8", "tools/view.py", "--rom", a.rom, "--out", str(out), "--jobs", str(a.jobs),
                          *(x for f in [*fams, "arm9"] for x in ("--all", f))], QA / "view.txt", 7200)
        print((QA / "view.txt").read_text(encoding="utf-8").strip()[-400:])
        if r:
            bad.append(f"view.py: exit {r}")
        cover("view", text_sheets(out, order))
    print("\n".join(bad))
    sheets = len(list(TOUR.rglob("*.png")))
    print(f"{len(names)} scenes and flows, {sheets} sheets, {len(bad)} problems, {time.monotonic() - start:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
