"""arm9text.py: the Japanese strings inside arm9 and the pointers to them (docs/re/text.md).

A string is a 4-byte aligned run in RANGE that ends with NUL, decodes as cp932, holds at least one two-byte character
and has at least one pointer word to its start. `python -X utf8 tools/arm9text.py` lists them with their pointer count."""
import re
import struct
import sys

BASE = 0x02000000
RANGE = (0x0208CFB0, 0x020B6E80)
# One-byte codes from 80 up (half-width kana, FF) are never text here, only numbers that look like it.
TEXT = re.compile(rb"(?:[\x20-\x7e\n]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+")


class Arm9Text:
    """strings: {address: bytes}, editable; refs: {address: [addresses of the pointer words]}."""

    def __init__(self, arm9):
        self.arm9 = bytes(arm9)
        refs = {}
        for i, (v,) in enumerate(struct.iter_unpack("<I", self.arm9[:len(self.arm9) & ~3])):
            if RANGE[0] <= v < RANGE[1] and not v & 3:
                refs.setdefault(v, []).append(BASE + 4 * i)
        self.strings, self.room, self.refs = {}, {}, {}
        for a in sorted(refs):
            s = self.read(a)
            if s is None:
                continue
            if self.room and a < last + self.room[last]:
                raise ValueError(f"{a:08X} points into the string at {last:08X}")
            last = a
            self.strings[a], self.refs[a] = s, refs[a]
            # room up to the next aligned word that isn't padding, or that something points to
            end = a + (len(s) + 4 & ~3)
            self.room[a] = end - a
        self.orig = dict(self.strings)

    def read(self, a):
        """The string at a, None if it isn't text. What comes before it says nothing: some follow a table directly."""
        o = a - BASE
        s = self.arm9[o:self.arm9.index(b"\0", o)]
        if not TEXT.fullmatch(s) or s.isascii():
            return None
        if any(self.arm9[o + len(s):o + (len(s) + 4 & ~3)]):
            return None  # not zero padded
        try:
            return s if s.decode("cp932").encode("cp932") == s else None
        except UnicodeDecodeError:
            return None

    def save(self):
        """arm9 with every string written back into its slot and every pointer word set."""
        out = bytearray(self.arm9)
        for a, s in self.strings.items():
            if len(s) + 1 > self.room[a]:
                raise ValueError(f"{a:08X}: {len(s) + 1} bytes, the slot holds {self.room[a]}")
            out[a - BASE:a - BASE + self.room[a]] = s.ljust(self.room[a], b"\0")
            for r in self.refs[a]:
                struct.pack_into("<I", out, r - BASE, a)
        return bytes(out)


def main():
    import ndspy.rom

    import build
    t = Arm9Text(ndspy.rom.NintendoDSRom(build.ROM.read_bytes()).arm9)
    for a, s in t.strings.items():
        print(f"{a:08X}\t{len(t.refs[a])}\t{s.decode('cp932')!r}")
    print(len(t.strings), "strings", sum(len(s.decode("cp932")) for s in t.strings.values()), "characters", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
