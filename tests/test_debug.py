"""The debug tool's lists against the ROM: event ids, scene names, viewer strings. The emulator runs are tools/debug_check.py."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import events  # noqa: E402
import view  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")


@pytest.fixture(scope="module")
def src():
    return view.Strings(build.ROM)


def test_every_script_has_an_event_id(src):
    names = events.table(src.arm9)
    in_rom = [n for n in src.rom.filenames["data"].files if n.endswith(".kds")]
    assert len(names) == 422 and sorted(names) == sorted(in_rom)


def test_scene_list_matches_the_definitions(src):
    lines = [ln for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
             if ln and not ln.startswith("#")]
    listed = [ln.split("\t")[0] for ln in lines]
    defined = re.findall(r"^  (\w+) = \{", (ROOT / "tools/debug/scenes.lua").read_text(encoding="utf-8"), re.M)
    scripts = events.table(src.arm9)
    assert len(set(listed)) == len(listed)
    assert [n for n in listed if not n.startswith("ev_")] == defined
    assert all(f"eve_{n[3:]}.kds" in scripts for n in listed if n.startswith("ev_"))


def test_viewer_resolves_ids(src):
    assert [i for i, _ in src.resolve("eve_rabi_a01:1-3")] == [f"eve_rabi_a01:{n}" for n in (1, 2, 3)]
    assert src.resolve("arm9:0208EE88")[0][1].decode("cp932") == "砂場"
    assert len(src.resolve("furo")) > 36 * 5
