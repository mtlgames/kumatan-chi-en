"""build.py: original ROM + the repo's English files -> build/kumatan-chi_en.nds.

Checks the dump against rom.sha1 first. With no edits the output is byte-identical to the original (tests/test_build.py)."""
import sys
from pathlib import Path

import ndspy.rom

import check_rom
import ndsrom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Kumatan Chi (Japan).nds"
OUT = ROOT / "build" / "kumatan-chi_en.nds"


def build(orig):
    """The finished image as bytes, from the original image."""
    rom = ndspy.rom.NintendoDSRom(orig)
    return ndsrom.save(rom, orig)


def main():
    check_rom.check()
    data = build(ROM.read_bytes())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(data)
    print(f"built {OUT.relative_to(ROOT).as_posix()} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
