"""The redrawn pictures against the survey in docs/re/graphics.md, and the captions of the opening movie."""
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import captions  # noqa: E402
import engine  # noqa: E402
import parts  # noqa: E402
import redraw  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")
SURVEY = ROOT / "docs" / "re" / "graphics.md"
SMUDGE = "gallery_05_s.ncgr"  # its survey row says why this one of the row's files stays


def survey():
    """{id: (files, plan)}"""
    out = {}
    for line in SURVEY.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split(" | ")]
        if len(cells) == 5 and re.search(r"`\w+\.\w+`", cells[1]):
            out[cells[0]] = ([f.lower() for f in re.findall(r"`([\w.]+)`", cells[1])], cells[4])
    return out


@needs_rom
def test_every_row_of_the_survey_is_redrawn():
    """Each file of a Done row really changes, each redrawn file is one of the ROM's and keeps its size."""
    rom = ndspy.rom.NintendoDSRom(build.ROM.read_bytes())
    files = {Path(path).name.lower(): data for _, path, data in parts.files(rom)}
    new = {name: part.save() for name, part in redraw.redrawn(files).items()}
    assert set(new) <= set(files)
    changed = {n for n, data in new.items() if data != files[n]}
    rows = survey()
    assert len(rows) >= 30 and all(plan.startswith(("Done", "Keep")) for _, plan in rows.values())
    done = {f for names, plan in rows.values() if not plan.startswith("Keep") for f in names} - {"op.mods", SMUDGE}
    assert not done - changed
    assert not {n for n in changed if n.endswith((".ncgr", ".ftx"))} - {f for names, _ in rows.values() for f in names}
    assert [n for n in new if n.endswith(".ftx") and len(new[n]) != len(files[n])] == []


@needs_rom
def test_keyboard_changes_only_the_case_keys():
    """A and a stand on the letter pages (cells 2 and 3) in place of 大 and 小; the kana pages stay as they are."""
    rom = ndspy.rom.NintendoDSRom(build.ROM.read_bytes())
    files = {Path(path).name.lower(): data for _, path, data in parts.files(rom)}
    new = {**files, **{name: part.save() for name, part in redraw.labels(files).items()}}
    was, now = (redraw.Bank(f, "gui_cell_panel01") for f in (files, new))
    for cell, want in enumerate([set(), set(), {115}, {115}]):
        assert len(was.cells[cell]) == len(now.cells[cell])
        pairs = list(zip(was.cells[cell], now.cells[cell]))
        assert all(a.attrs() == b.attrs() for a, b in pairs)
        assert {a.tile for a, b in pairs if (was.art(a) != now.art(b)).any()} == want
    keys = now.art(next(s for s in now.cells[2] if s.tile == 115))
    for top, letter in ((0, "A"), (16, "a")):
        ink = keys[top:top + 15, :15] == 5
        mask = redraw.letters(letter, bold=True)
        assert (ink[ink.any(axis=1)][:, ink.any(axis=0)] == mask[mask.any(axis=1)]).all()


def test_captions_follow_each_other_and_fit():
    at = 0x02200000
    raw = captions.block(at)
    table = []
    while not table or table[-1][0] != 0xFFFFFFFF:
        table.append(struct.unpack_from("<II", raw, 8 * len(table)))
    times = [t for t, _ in table]
    assert times == sorted(set(times)) and len(table) == 2 * len(captions.rows()) + 1
    assert [bool(p) for _, p in table] == [False, True] * len(captions.rows()) + [False]
    for _, p in table:
        if p:
            n = struct.unpack_from("<I", raw, p - at)[0]
            size, wide, to, _ = struct.unpack_from("<HBBI", raw, p - at + 4 + 8 * n)
            assert n <= captions.SPRITES and (size, wide, to) == (n * 512, 2, 4)
            for i in range(n):
                a0, a1, a2 = struct.unpack_from("<3H", raw, p - at + 4 + 8 * i)
                assert (a0 & 255) + 32 <= 192 and (a1 & 511) + 64 <= 256
                assert (a2 & 1023) * 128 + 1024 <= 65 * 1024  # the KiB the game leaves free


def test_the_caption_code_uses_its_own_table():
    prog, labels = engine.code()
    assert labels["CAPTIONS"] == engine.CODE + len(prog)
