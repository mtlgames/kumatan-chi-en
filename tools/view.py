"""view.py: show strings in the game's own speech bubble, one shot each (tools/debug/viewer.lua).

    python -X utf8 tools/view.py --out work/qa/view eve_rabi_a01:1-5 arm9:0208EE88 [--rom build/kumatan-chi_en.nds]
    python -X utf8 tools/view.py --out work/qa/view --all furo --jobs 4      every string of a family (or: arm9)

Ids: FILE:N or FILE:N-M for script strings (0 = title), arm9:ADDR for an arm9 string (tests/test_recon.py says which
exist). The text is read from --rom, so the same ids work on the English build while arm9 strings keep their place.
Writes OUT/<block>/v0001.png..., OUT/index.tsv (id, shot, text) and exits 1 when a string was not shown. A text that
appears twice is shown once; the index then points both ids to the same shot."""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ndspy.code
import ndspy.rom

import build
from kds import Kds
from skill import SKILL

BASE = 0x2000000
TEXT = (0x208CFB0, 0x20B6E80)  # arm9 strings, docs/re/text.md
MAX_BYTES = 99  # the window's own buffer, docs/re/engine.md


class Strings:
    def __init__(self, path):
        self.rom = ndspy.rom.NintendoDSRom(Path(path).read_bytes())
        self.arm9 = bytes(ndspy.code.MainCodeFile(self.rom.arm9, self.rom.arm9RamAddress).save())

    def script(self, name):
        return Kds(bytes(self.rom.getFileByName(f"data/{name}.kds"))).strings

    def scripts(self, family):
        names = [n[:-4] for n in self.rom.filenames["data"].files if n.endswith(".kds")]
        return [n for n in names if n.split("_")[1] == family]

    def arm9_at(self, addr):
        o = addr - BASE
        return self.arm9[o:self.arm9.index(b"\0", o)]

    def arm9_all(self):
        """Addresses of the strings that some word points to and that hold Japanese."""
        import struct
        lo, hi = TEXT
        words = struct.unpack_from(f"<{len(self.arm9) // 4}I", self.arm9)
        out = []
        for a in sorted({w for w in words if lo <= w < hi and w % 4 == 0}):
            raw = self.arm9_at(a)
            try:
                text = raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            if any(ord(c) > 0x7F for c in text) and all(c == "\n" or c.isprintable() or c == "\u3000" for c in text):
                out.append(a)
        return out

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


STAGES = {"bubble": (0, 1), "shop": (342, 0)}  # event to play in, its first spoken string; the shop box has 3 lines


def show(rom, out, stage, block):
    """Runs one block of [(id, bytes)]; returns {id: shot path} of what was shown."""
    event, str0 = STAGES[stage]
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("v*.png"):
        old.unlink()
    lst = out / "strings.lua"
    lst.write_text("return {\n" + "".join(f'  {{ "{i}", "{s.hex()}" }},\n' for i, s in block) + "}\n", encoding="ascii")
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out),
           "--script", "tools/debug/warp.lua", "--script", "tools/debug/viewer.lua",
           "--var", "STATE=9", "--var", f"EVENT={event}", "--var", f"STR0={str0}", "--var", f"VIEW=[[{lst.resolve().as_posix()}]]",
           "--frames", str(400 + 120 * len(block)), "--stall", "120"]
    r = subprocess.run(cmd, cwd=build.ROOT, capture_output=True, text=True, encoding="utf-8")
    log = (out / "log.txt").read_text(encoding="utf-8") if (out / "log.txt").exists() else ""
    shown = {i: out / f"v{int(n):04}.png" for n, i in re.findall(r"^SHOW (\d+) (\S+)$", log, re.M)}
    if r.returncode or f"VIEW END {len(block)} strings" not in log:
        print(f"{out.name}: exit {r.returncode}, {len(shown)} of {len(block)} shown\n{(r.stdout + r.stderr)[-600:]}")
    return shown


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
    long = [i for i, s in todo if len(s) > MAX_BYTES]
    if long:
        print(f"{len(long)} strings do not fit the window's {MAX_BYTES} bytes: {' '.join(long[:8])}")
    owner, unique = {}, []
    for i, s in todo:
        if s.strip() and len(s) <= MAX_BYTES and s not in owner:
            owner[s] = i
            unique.append((i, s))
    blocks = []
    for stage in STAGES:
        part = [x for x in unique if (stage == "shop") == (x[1].count(b"\n") > 1 or x[0].startswith("eve_sumo"))]
        blocks += [(stage, part[k:k + a.block]) for k in range(0, len(part), a.block)]
    with ThreadPoolExecutor(a.jobs) as ex:
        results = list(ex.map(lambda kb: show(a.rom, a.out / f"b{kb[0]:03}", *kb[1]), enumerate(blocks)))
    shown = {i: p for r in results for i, p in r.items()}
    with open(a.out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        for i, s in todo:
            shot = shown.get(owner.get(s))
            text = s.decode("cp932").replace("\n", "\\n")
            f.write(f"{i}\t{shot.relative_to(a.out).as_posix() if shot else '-'}\t{text}\n")
    missing = [i for i, _ in unique if i not in shown] + long
    print(f"{len(todo)} ids, {len(unique)} different texts, {len(shown)} shown, {len(missing)} missing -> {a.out}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
