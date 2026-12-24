"""build.py: original ROM + the repo's English files -> build/kumatan-chi_en.nds.

Checks the dump against rom.sha1 first. Every part with a codec (parts.py) is decoded and written again, so with no edits
the output is byte-identical to the original only if every codec is lossless (tests/test_build.py)."""
import sys
from pathlib import Path

import ndspy.rom

import check_rom
import engine
import ndsrom
import parts
from arm9text import Arm9Text
from nitro import Banner

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Kumatan Chi (Japan).nds"
OUT = ROOT / "build" / "kumatan-chi_en.nds"


def build(orig, edit=lambda name, part: None, english=False):
    """The finished image as bytes, from the original image. edit(name, part) may change each decoded part in place:
    name is the file's path, "arm9" or "banner". english: with the changes of engine.py, as every real build."""
    rom = ndspy.rom.NintendoDSRom(orig)

    def redo(name, codec, data):
        part = codec(data)
        edit(name, part)
        if english and name == "arm9":
            return engine.patch(part)
        if english and name.lower().endswith("/kumafont.nftr"):
            engine.font(part)
        return part.save()
    for fid, path, data in parts.files(rom):
        codec = parts.codec(path)
        if codec:
            rom.files[fid] = redo(path, codec, data)
    rom.arm9 = redo("arm9", Arm9Text, rom.arm9)
    rom.iconBanner = redo("banner", Banner, rom.iconBanner)
    return ndsrom.save(rom, orig)


def pictures(orig):
    """edit(name, part) that puts in the redrawn pictures (redraw.py)."""
    import redraw
    return redraw.editor({path.rsplit("/", 1)[-1].lower(): data
                          for _, path, data in parts.files(ndspy.rom.NintendoDSRom(orig))})


def main():
    import script  # here, not on top: script.py imports this module
    check_rom.check()
    orig = ROM.read_bytes()
    text, art = script.editor(script.load(), english=True), pictures(orig)

    def edit(name, part):
        text(name, part)
        art(name, part)
    data = build(orig, edit, english=True)
    # another path as the argument: a build beside the one that emulators are running just now
    out = ROOT / sys.argv[1] if len(sys.argv) > 1 else OUT
    out.parent.mkdir(exist_ok=True)
    # Rewriting the same 64 MB makes the next emulator boot about 15 s slower (measured), so only write a changed image.
    same = out.is_file() and out.read_bytes() == data
    if not same:
        out.write_bytes(data)
    print(f"built {out.relative_to(ROOT).as_posix()}({len(data)} bytes{', unchanged' if same else ''})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
