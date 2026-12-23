"""kds.py: the event scripts (.kds): header, 4-byte commands, then NUL-terminated Shift-JIS strings.

Format: docs/re/text.md. `python -X utf8 tools/kds.py FILE.kds` prints one script with its commands and strings."""
import struct
import sys
from pathlib import Path


class Kds:
    """cmds: [(who, op, value)], strings: [bytes]."""

    def __init__(self, data):
        magic, zero, n_cmds, n_strings = struct.unpack_from("<4sIII", data)
        if magic != b"KDSB" or zero:
            raise ValueError("not a KDSB file")
        self.cmds = [struct.unpack_from("<BBh", data, 16 + 4 * i) for i in range(n_cmds)]
        parts = data[16 + 4 * n_cmds:].split(b"\0")
        self.strings, tail = parts[:n_strings], parts[n_strings:]
        if len(self.strings) != n_strings or tail != [b""]:
            raise ValueError(f"{n_strings} strings in the header, {len(parts) - 1} in the pool")

    def save(self):
        return (struct.pack("<4sIII", b"KDSB", 0, len(self.cmds), len(self.strings))
                + b"".join(struct.pack("<BBh", *c) for c in self.cmds)
                + b"".join(s + b"\0" for s in self.strings))


def main():
    k = Kds(Path(sys.argv[1]).read_bytes())
    for i, (who, op, val) in enumerate(k.cmds):
        print(f"{i:4} {who:02x} {op:02x} {val}")
    for i, s in enumerate(k.strings):
        print(i, repr(s.decode("cp932")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
