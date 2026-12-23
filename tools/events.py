"""events.py: event id -> script file, the way the game computes it (arm9 020527E4 and 02052C48).

`python -X utf8 tools/events.py` prints id, file and title of all of them (needs work/unpacked, tools/unpack.py)."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNPACKED = ROOT / "work" / "unpacked"
BASE = 0x2000000
FAMILIES, STARTS = 0x2087CF4, 0x2087D28  # 5-byte names; per family 26 u16: the first id of each letter
N_FAMILIES, ROW = 10, 26


def table(arm9):
    """[file name] by event id."""
    def name(i):
        o = FAMILIES - BASE + 5 * i
        return arm9[o:o + 4].decode("ascii").lower()
    rows = [struct.unpack_from(f"<{ROW}H", arm9, STARTS - BASE + 2 * ROW * i) for i in range(N_FAMILIES + 1)]
    out = []
    for f in range(N_FAMILIES):
        end = rows[f + 1][0]
        starts = [rows[f][0]] + [v for v in rows[f][1:] if v]
        for letter, a in enumerate(starts):
            b = starts[letter + 1] if letter + 1 < len(starts) else end
            if a != len(out):
                raise ValueError(f"family {name(f)} letter {letter}: id {a}, expected {len(out)}")
            out += [f"eve_{name(f)}_{chr(97 + letter)}{n + 1:02}.kds" for n in range(b - a)]
    return out


def main():
    from kds import Kds
    names = table((UNPACKED / "arm9.bin").read_bytes())
    for i, n in enumerate(names):
        p = UNPACKED / "data" / n
        first = Kds(p.read_bytes()).strings[0].decode("cp932") if p.exists() else "MISSING"
        print(f"{i:3} {i:#05x} {n} {first!r}")
    left = {p.name for p in (UNPACKED / "data").glob("*.kds")} - set(names)
    print("files without an id:", sorted(left))
    return 0


if __name__ == "__main__":
    sys.exit(main())
