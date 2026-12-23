"""The facts in docs/re/ that later phases build on, checked against the original ROM."""
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import kds  # noqa: E402
import nftr  # noqa: E402
import unpack  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")
TEXT_OPS = (0x09, 0x0F, 0x10, 0x16)
BASE = 0x2000000


@pytest.fixture(scope="module")
def rom():
    return ndspy.rom.NintendoDSRom(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def files(rom):
    return {path.split("/")[-1]: data for _, path, data in unpack.files(rom)}


def test_scripts_roundtrip_and_string_counts(files):
    scripts = {n: d for n, d in files.items() if n.endswith(".kds")}
    assert len(scripts) == 422
    total = 0
    for name, data in scripts.items():
        k = kds.Kds(data)
        assert k.save() == data, name
        extra = 0 if name.startswith("eve_sumo") else 1  # string 0 is the event title
        assert len(k.strings) == extra + sum(op in TEXT_OPS for _, op, _ in k.cmds), name
        total += len(k.strings)
        for s in k.strings:
            assert s.decode("cp932").encode("cp932") == s, name
    assert total == 7016


def test_font_has_every_script_character(files):
    font = nftr.Nftr(files["kumafont.nftr"])
    missing = set()
    for name, data in files.items():
        if name.endswith(".kds"):
            for s in kds.Kds(data).strings:
                for c in s.decode("cp932").replace("\n", "").replace("%1", ""):
                    code = c.encode("cp932")
                    if int.from_bytes(code, "big") not in font.map and c not in " \u3000":
                        missing.add(c)
    assert not missing


def test_arm9_layout(rom):
    arm9 = rom.arm9
    word = lambda a: struct.unpack_from("<I", arm9, a - BASE)[0]
    assert word(0x2000BB0) == word(0x2005648) == 0x218E720  # heap start, stored twice
    assert arm9[0x20940F8 - BASE:].startswith(b"KumaFont.NFTR\0")
    # the zero run that looks free is pointed into
    hits = sum(0x2096248 <= v < 0x20972CC for v, in struct.iter_unpack("<I", arm9[:len(arm9) & ~3]))
    assert hits > 1000


def test_graphics_survey_names_real_files(files):
    text = (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")
    rows = [r.split("|") for r in text.splitlines() if r.count("|") == 6 and "`" in r]
    assert len(rows) >= 25
    for r in rows:
        names = re.findall(r"`([^`]+)`", r[2])
        assert names, r[1]
        assert not [n for n in names if n not in files], r[1]
        assert r[5].strip().startswith(("Todo", "Keep", "Done")), r[1]
