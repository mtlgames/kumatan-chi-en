"""unpack.py: every file of the original ROM -> work/unpacked/ (same folders), plus arm9.bin and arm7.bin.

`--list` prints id, size, first 4 bytes and path instead. Nothing here is committed: it is the game's own data."""
import sys
from pathlib import Path

import ndspy.code
import ndspy.rom

import build

OUT = build.ROOT / "work" / "unpacked"


def files(rom):
    """(file id, path, bytes) for every named file."""
    def walk(folder, base):
        for i, name in enumerate(folder.files):
            yield folder.firstID + i, base + name
        for name, sub in folder.folders:
            yield from walk(sub, base + name + "/")
    for fid, path in walk(rom.filenames, ""):
        yield fid, path, rom.files[fid]


def main():
    rom = ndspy.rom.NintendoDSRom(build.ROM.read_bytes())
    if "--list" in sys.argv:
        for fid, path, data in files(rom):
            print(fid, len(data), data[:4], path)
        return 0
    n = 0
    for _, path, data in files(rom):
        dst = OUT / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        n += 1
    (OUT / "arm9.bin").write_bytes(ndspy.code.MainCodeFile(rom.arm9, rom.arm9RamAddress).save())
    (OUT / "arm7.bin").write_bytes(rom.arm7)
    print(f"{n} files -> {OUT}; arm9 at {rom.arm9RamAddress:#x} entry {rom.arm9EntryAddress:#x}, "
          f"{len(rom.arm9)} bytes stored; footer {rom.arm9PostData.hex()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
