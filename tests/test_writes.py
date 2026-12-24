"""The real English build writes only where it means to. Files grow and move, so the image is compared file by file, and
arm9 byte by byte with romdiff.py: text slots, the pointers to them, the hooks of engine.py and the block it adds."""
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import engine  # noqa: E402
import parts  # noqa: E402
import redraw  # noqa: E402
import romdiff  # noqa: E402
import script  # noqa: E402
from arm9text import Arm9Text  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")
BASE = engine.BASE
JAPANESE = re.compile("[\u3041-\u30fa\u4e00-\u9fff]")
# Header fields that follow from new sizes and places: arm9 size, file name table, FAT, banner, used size, two reserved
# bytes that keep the header's CRC as it was (tools/ndsrom.py)
HEADER = [(0x2C, 0x30), (0x20, 0x24), (0x30, 0x34), (0x40, 0x54), (0x68, 0x6C), (0x70, 0x74), (0x80, 0x84), (0xBE, 0xC0)]


@pytest.fixture(scope="module")
def images():
    orig = build.ROM.read_bytes()
    text, art = script.editor(script.load(), english=True), build.pictures(orig)

    def edit(name, part):
        text(name, part)
        art(name, part)
    return orig, build.build(orig, edit, english=True)


@pytest.fixture(scope="module")
def roms(images):
    return tuple(ndspy.rom.NintendoDSRom(i) for i in images)


def test_the_header_keeps_all_but_sizes_and_places(images):
    old, new = (i[:0x4000] for i in images)
    allowed = {a for lo, hi in HEADER for a in range(lo, hi)}
    wrong = [hex(i) for i in range(0x4000) if old[i] != new[i] and i not in allowed]
    assert not wrong
    assert len(images[0]) == len(images[1])


def test_code_that_is_not_ours_stays(roms):
    old, new = roms
    assert old.arm7 == new.arm7 and old.arm9OverlayTable == new.arm9OverlayTable
    assert old.arm7OverlayTable == new.arm7OverlayTable and len(old.files) == len(new.files)
    named = {fid for fid, _, _ in parts.files(old)}
    changed = [i for i in range(len(old.files)) if i not in named and old.files[i] != new.files[i]]
    assert not changed  # overlays


def test_only_scripts_font_and_redrawn_pictures_change(roms):
    old, new = ({p: d for _, p, d in parts.files(r)} for r in roms)
    assert list(old) == list(new)
    art = redraw.redrawn({p.rsplit("/", 1)[-1].lower(): d for p, d in old.items()})
    pictures = {p for p in old if p.rsplit("/", 1)[-1].lower() in art}
    scripts = {p for p in old if p.lower().endswith(".kds")}
    changed = {p for p in old if old[p] != new[p]}
    assert changed <= pictures | scripts | {"data/kumafont.nftr"}  # that each picture changes: test_redraw.py
    assert len(changed & scripts) > 400 and changed & pictures
    for p in scripts:
        a, b = (parts.codec(p)(x[p]) for x in (old, new))
        assert a.cmds == b.cmds and len(a.strings) == len(b.strings), p


def test_arm9_changes_only_text_pointers_and_hooks(roms):
    old, new = bytes(roms[0].arm9), bytes(roms[1].arm9)
    text = Arm9Text(old)
    first = struct.unpack_from("<I", old, engine.PARAMS - BASE)[0] - BASE  # the block goes in here, before the list
    allowed = [range(a - BASE, a - BASE + text.room[a]) for a in text.strings]
    allowed += [range(r - BASE, r - BASE + 4) for refs in text.refs.values() for r in refs]
    allowed += [range(a - BASE, a - BASE + 4) for a, _, _ in engine.HOOKS]
    allowed += [range(a - BASE, a - BASE + n) for a, n in ((engine.PARAMS, 8), (engine.ARENA_LO, 4))]
    errors, count = romdiff.check(old[:first], new[:first], allowed, [])
    assert not errors
    assert count > 10000
    end = struct.unpack_from("<I", new, engine.PARAMS - BASE)[0] - BASE
    assert new[end:end + len(old) - first] == old[first:]  # the original's autoload list, then our entry
    assert struct.unpack_from("<II", new, len(new) - 12) == (engine.NEW, end - first)


def test_no_japanese_is_left_where_text_is_read(roms):
    """Every pointer to text in arm9 and every script line of the built image."""
    old, new = roms
    text, read = Arm9Text(old.arm9), engine.ram(bytes(new.arm9))
    left = []
    for refs in text.refs.values():
        for r in refs:
            s = read(struct.unpack_from("<I", new.arm9, r - BASE)[0]).decode("cp932")
            if JAPANESE.search(s):
                left.append(f"{r:08X} {s!r}")
    for _, p, d in parts.files(new):
        if p.lower().endswith(".kds"):
            left += [f"{p} {s!r}" for s in (x.decode("cp932") for x in parts.codec(p)(d).strings) if JAPANESE.search(s)]
    assert not left
    assert not [s for s in Arm9Text(new.arm9).strings.values() if JAPANESE.search(s.decode("cp932"))]
