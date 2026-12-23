"""Identity build: every part decoded and written again with no edits gives the original image back, byte for byte."""
import sys
from collections import Counter
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import parts  # noqa: E402
from arm9text import Arm9Text  # noqa: E402
from nitro import Banner  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")


@pytest.fixture(scope="module")
def orig():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def rom(orig):
    return ndspy.rom.NintendoDSRom(orig)


def test_each_part_roundtrips(rom):
    """Names the part that broke, which the whole-image test can't."""
    seen, bad = Counter(), []
    for _, path, data in parts.files(rom):
        codec = parts.codec(path)
        if not codec:
            continue
        part = codec(data)
        if hasattr(part, "set_pixels"):
            part.set_pixels(part.pixels())
        for t in getattr(part, "textures", []):
            t.set_pixels(t.pixels())
        seen[path.rsplit(".")[-1].lower()] += 1
        if part.save() != data:
            bad.append(path)
    assert not bad
    assert seen == {"kds": 422, "nftr": 2, "ncgr": 120, "nclr": 109, "nscr": 173, "ncer": 9, "ftx": 203}
    text = Arm9Text(rom.arm9)
    same = text.save() == rom.arm9
    assert same, "arm9"
    assert len(text.strings) == 4978
    assert Banner(rom.iconBanner).save() == rom.iconBanner


def test_identity(orig):
    same = build.build(orig) == orig  # outside the assert: pytest takes long to print two different 64 MB images
    assert same, "test_each_part_roundtrips names the part"


def test_edits_reach_the_image_and_nothing_else_changes(orig, rom):
    """The identity test would also pass if the build ignored its parts, so change one of each kind."""
    longer = "Much longer than the Japanese line it replaces, so the file grows.".encode("cp932")
    script, tiles = "data/eve_prol_a01.kds", "data/gui_cell_title01.NCGR"
    where = 0x0208EE88

    def edit(name, part):
        if name == script:
            part.strings[1] = longer
        elif name == tiles:
            px = bytearray(part.pixels())
            px[0] ^= 1
            part.set_pixels(px)
        elif name == "arm9":
            part.strings[where] = b"Test"
        elif name == "banner":
            part.titles[1] = "Kumatanchi\nDimple"
    out = build.build(orig, edit)
    assert len(out) == len(orig)
    new = ndspy.rom.NintendoDSRom(out)
    before = {p: d for _, p, d in parts.files(rom)}
    after = {p: d for _, p, d in parts.files(new)}
    assert {p for p in before if before[p] != after[p]} == {script, tiles}
    assert parts.codec(script)(after[script]).strings[1] == longer
    assert new.arm9[where - 0x2000000:].startswith(b"Test\0")
    diff = [i for i, (a, b) in enumerate(zip(rom.arm9, new.arm9, strict=True)) if a != b]
    assert where - 0x2000000 <= diff[0] and diff[-1] < where - 0x2000000 + Arm9Text(rom.arm9).room[where]
    assert Banner(new.iconBanner).titles[:2] == ["くまたんち\nディンプル", "Kumatanchi\nDimple"]
