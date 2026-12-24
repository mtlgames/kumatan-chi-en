"""view.py: show strings in the game's own speech bubble, one shot each (tools/debug/viewer.lua). Texts of signs, items and
credits, up to three wide lines, go into the hanging board and the item window instead (boxview.lua).

    python -X utf8 tools/view.py --out work/qa/view eve_rabi_a01:1-5 arm9:0208EE88 [--rom build/kumatan-chi_en.nds]
    python -X utf8 tools/view.py --out work/qa/view --all furo --jobs 4      every string of a family (or: arm9)

Ids: FILE:N or FILE:N-M for script strings (0 = title), arm9:ADDR for an arm9 string (tests/test_recon.py says which
exist). The text is read from --rom, so the same ids work on every build of ours: arm9 strings are found by their pointers.
Writes OUT/<block>/v0001.png..., OUT/index.tsv (id, shot, text) and exits 1 when a string was not shown. A text that
appears twice is shown once; the index then points both ids to the same shot. The last letter of a block tells
where it was shown (STAGES). A block whose texts, engine and pictures are the same as last time is not run again."""
import argparse
import functools
import hashlib
import re
import struct
import subprocess
import sys
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.code
import ndspy.rom

import build
import engine
import parts
import script
from arm9text import Arm9Text
from kds import Kds
from skill import SKILL

MAX_BYTES = 99  # the window's own buffer, docs/re/engine.md; on our engine viewer.lua's buffer is the limit
MAX_BYTES_ENGLISH = 159


class Strings:
    def __init__(self, path):
        self.rom = ndspy.rom.NintendoDSRom(Path(path).read_bytes())
        self.arm9 = bytes(ndspy.code.MainCodeFile(self.rom.arm9, self.rom.arm9RamAddress).save())
        self.max_bytes = MAX_BYTES_ENGLISH if engine.patched(self.arm9) else MAX_BYTES
        self.read = engine.ram(self.arm9)

    def script(self, name):
        return Kds(bytes(self.rom.getFileByName(f"data/{name}.kds"))).strings

    def scripts(self, family):
        names = [n[:-4] for n in self.rom.filenames["data"].files if n.endswith(".kds")]
        return [n for n in names if n.split("_")[1] == family]

    @functools.cached_property
    def refs(self):
        """{address in the original: [pointer words]}: the ids of script/arm9/ on any build."""
        return Arm9Text(ndspy.rom.NintendoDSRom(build.ROM.read_bytes()).arm9).refs

    def arm9_at(self, addr):
        """The text of arm9:addr, wherever the build put it."""
        return self.read(struct.unpack_from("<I", self.arm9, self.refs[addr][0] - engine.BASE)[0])

    def arm9_all(self):
        return list(self.refs)

    def resolve(self, spec):
        """[(id, bytes)] for one id, a range or a --all name."""
        name, _, rest = spec.partition(":")
        if name == "arm9":
            addrs = [int(rest, 16)] if rest else self.arm9_all()
            return [(f"arm9:{a:08X}", self.arm9_at(a)) for a in addrs]
        if not rest:
            return [x for n in self.scripts(name) for x in self.resolve(f"{n}:0-999")]
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", rest)
        strings = self.script(name)
        lo, hi = int(m[1]), int(m[2] or m[1])
        return [(f"{name}:{i}", s) for i, s in enumerate(strings) if lo <= i <= hi]


Stage = namedtuple("Stage", "letter lua vars")
STAGES = {  # letter: ends the names of its blocks; EVENT: the event to play in, STR0: its first spoken string
    "bubble": Stage("", "viewer", ["STATE=9", "EVENT=0", "STR0=1"]),
    "shop": Stage("s", "viewer", ["STATE=9", "EVENT=342", "STR0=0"]),               # Sumomo's bubble, 3 lines
    "sign": Stage("g", "boxview", ["SCENE='item_info'", "WINDOW=2"]),               # the hanging board, 208 px
    "description": Stage("d", "boxview", ["SCENE='item_info3'", "WINDOW=4"]),        # the text in an item's window, 182 px
}


@functools.lru_cache
def boxes():
    return {e["id"]: e.get("box") for doc in script.load().values() for e in doc["entries"]}


def stage_of(ident, raw):
    """Two lines go into a common bubble; what may have three goes where the game shows it."""
    box = boxes().get(ident)
    if ident.startswith("eve_sumo") or box == "shop":
        return "shop"
    if box in ("sign", "credits", "description", "price"):
        return "description" if box in ("description", "price") else "sign"
    return "shop" if raw.count(b"\n") > 1 else "bubble"


def show(rom, out, stage, block):
    """Runs one block of [(id, bytes)]; returns {id: shot path} of what was shown."""
    out.mkdir(parents=True, exist_ok=True)
    lst, done = out / "strings.lua", out / "done"
    text = "return {\n" + "".join(f'  {{ "{i}", "{s.hex()}" }},\n' for i, s in block) + "}\n"
    key = hashlib.sha1((engine_key(rom) + text).encode()).hexdigest()
    if done.is_file() and done.read_text(encoding="ascii") == key:
        return shots(out)
    done.unlink(missing_ok=True)
    for old in out.glob("v*.png"):
        old.unlink()
    lst.write_text(text, encoding="ascii")
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out),
           "--script", "tools/debug/warp.lua", "--script", f"tools/debug/{STAGES[stage].lua}.lua",
           *(x for v in STAGES[stage].vars for x in ("--var", v)), "--var", f"VIEW=[[{lst.resolve().as_posix()}]]",
           "--frames", str(900 + 120 * len(block)), "--stall", "120"]
    r = subprocess.run(cmd, cwd=build.ROOT, capture_output=True, text=True, encoding="utf-8")
    log = (out / "log.txt").read_text(encoding="utf-8") if (out / "log.txt").exists() else ""
    shown = shots(out)
    if r.returncode or f"VIEW END {len(block)} strings" not in log:
        print(f"{out.name}: exit {r.returncode}, {len(shown)} of {len(block)} shown\n{(r.stdout + r.stderr)[-600:]}")
    else:
        done.write_text(key, encoding="ascii")
    return shown


def shots(out):
    log = (out / "log.txt").read_text(encoding="utf-8") if (out / "log.txt").exists() else ""
    return {i: out / f"v{int(n):04}.png" for n, i in re.findall(r"^SHOW (\d+) (\S+)$", log, re.M)}


@functools.lru_cache
def engine_key(rom):
    """Hash of all a bubble's look depends on but its text: the ROM's files without the scripts, the engine, our Lua."""
    r = ndspy.rom.NintendoDSRom(Path(rom).read_bytes())
    h = hashlib.sha1()
    for fid, path, data in parts.files(r):
        if not path.endswith(".kds"):
            h.update(data)
    h.update(engine.code()[0] + repr(engine.HOOKS).encode() if engine.patched(Strings(rom).arm9) else b"original")
    for f in ("warp", "lib", "viewer", "boxview"):
        h.update((build.ROOT / f"tools/debug/{f}.lua").read_bytes())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="append", default=[], help="a script family (rabi, furo, ...) or arm9; repeatable")
    ap.add_argument("--rom", default=str(build.ROM))
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--block", type=int, default=150, help="strings per emulator run")
    a = ap.parse_args()
    src = Strings(a.rom)
    todo = [x for spec in a.ids + a.all for x in src.resolve(spec)]
    long = [i for i, s in todo if len(s) > src.max_bytes]
    if long:
        print(f"{len(long)} strings do not fit the window's {src.max_bytes} bytes: {' '.join(long[:8])}")
    owner, unique = {}, []
    for i, s in todo:
        if s.strip() and len(s) <= src.max_bytes and s not in owner:
            owner[s] = i
            unique.append((i, s))
    blocks = []
    for stage in STAGES:
        part = [x for x in unique if stage_of(*x) == stage]
        blocks += [(stage, part[k:k + a.block]) for k in range(0, len(part), a.block)]
    with ThreadPoolExecutor(a.jobs) as ex:
        engine_key(a.rom)  # once, before the threads
        results = list(ex.map(lambda kb: show(a.rom, a.out / f"b{kb[0]:03}{STAGES[kb[1][0]].letter}", *kb[1]), enumerate(blocks)))
    shown = {i: p for r in results for i, p in r.items()}
    with open(a.out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        for i, s in todo:
            shot = shown.get(owner.get(s))
            text = engine.decode(s).replace("\n", "\\n")
            f.write(f"{i}\t{shot.relative_to(a.out).as_posix() if shot else '-'}\t{text}\n")
    missing = [i for i, _ in unique if i not in shown] + long
    print(f"{len(todo)} ids, {len(unique)} different texts, {len(shown)} shown, {len(missing)} missing -> {a.out}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
