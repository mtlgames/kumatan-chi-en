"""arm9dis.py: work/unpacked/arm9.bin -> work/arm9.asm: ARM disassembly with literals and strings resolved.

`python -X utf8 tools/arm9dis.py` writes the whole listing; `... ADDR [COUNT]` prints one function-sized part;
`... --calls ADDR` lists the BL sites and pointer words that reach ADDR. Run tools/unpack.py first."""
import re
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "work" / "unpacked" / "arm9.bin"
BASE = 0x2000000
ITCM_SRC = 0x20B6E80  # autoload block copied to 0x1FF8000
CODE_END = 0x2078000  # data follows (a guess that only limits the listing)


def text_at(data, a):
    o = a - BASE
    if not 0 <= o < len(data):
        return ""
    raw = data[o:data.find(b"\0", o)][:40]
    try:
        t = raw.decode("cp932")
    except UnicodeDecodeError:
        return ""
    return repr(t) if len(t) > 1 and all(c.isprintable() or c in "\n\u3000" for c in t) else ""


def listing(data, start, end):
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    for a in range(start, end, 4):
        w = data[a - BASE:a - BASE + 4]
        ins = next(md.disasm(w, a), None)
        v = struct.unpack("<I", w)[0]
        if ins is None:
            yield f"{a:07x}  .word {v:08x} {text_at(data, v)}"
            continue
        note = ""
        m = re.search(r"\[pc(?:, #(-?\w+))?\]$", ins.op_str)
        if m and ins.mnemonic.startswith("ldr"):
            p = a + 8 + int(m[1] or "0", 0)
            if 0 <= p - BASE < len(data) - 3:
                lit = struct.unpack_from("<I", data, p - BASE)[0]
                note = f"  ; ={lit:#x} {text_at(data, lit)}"
        yield f"{a:07x}  {ins.mnemonic} {ins.op_str}{note}"


def calls(data, target):
    for o in range(0, len(data) - 3, 4):
        v = struct.unpack_from("<I", data, o)[0]
        if v == target:
            yield BASE + o, "word"
        elif (v >> 24) & 0xF in (0xA, 0xB) and v >> 28 != 15:
            d = v & 0xFFFFFF
            d -= (d & 0x800000) << 1
            if BASE + o + 8 + 4 * d == target:
                yield BASE + o, "bl" if (v >> 24) & 1 else "b"


def main():
    data = BIN.read_bytes()
    if len(sys.argv) > 2 and sys.argv[1] == "--calls":
        for a, kind in calls(data, int(sys.argv[2], 16)):
            print(f"{a:07x} {kind}")
    elif len(sys.argv) > 1:
        a = int(sys.argv[1], 16)
        if a >> 16 == 0x1FF:  # the ITCM block, stored at ITCM_SRC
            a += ITCM_SRC - 0x1FF8000
            print(f"; stored copy: subtract {ITCM_SRC - 0x1FF8000:#x} (calls out of the block show wrong targets)")
        for line in listing(data, a, a + 4 * int(sys.argv[2] if len(sys.argv) > 2 else 60)):
            print(line)
    else:
        out = ROOT / "work" / "arm9.asm"
        out.write_text("\n".join(listing(data, BASE, CODE_END)), encoding="utf-8")
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
