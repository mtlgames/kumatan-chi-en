"""The debug tool's lists against the ROM: event ids, scene names, viewer strings. The emulator runs are tools/debug_check.py."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import events  # noqa: E402
import script  # noqa: E402
import tour  # noqa: E402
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
    listed = [r[0] for r in tour.rows(tour.DEBUG / "scenes.tsv")]
    flows = {r[0]: next((o[6:] for o in r[2].split() if o.startswith("scene=")), r[0]) for r in tour.rows(tour.DEBUG / "flows.tsv")}
    defined = [a or b for a, b in re.findall(r"^  (\w+) = (?:\{|[A-Z_]+\()|, (flow_\w+) = [A-Z_]+\(",
                                             (tour.DEBUG / "scenes.lua").read_text(encoding="utf-8"), re.M)]
    scripts = events.table(src.arm9)
    assert len(set(listed)) == len(listed) and len(set(defined)) == len(defined) and not set(listed) & set(flows)
    only_flows = {n for n in defined if n.startswith(("flow_", "saved_"))}
    assert [n for n in listed if not n.startswith("ev_")] == [n for n in defined if n not in only_flows | {"item_info3"}]
    assert only_flows <= set(flows) and all(s in defined or s in listed or s.startswith("ev_") for s in flows.values())
    assert all(f"eve_{n[3:]}.kds" in scripts for n in [*listed, *flows.values()] if n.startswith("ev_"))


def test_tour_lists_are_whole(src):
    """Four columns each, ids that exist; a scene's cache key knows its own lines."""
    ids = {e["id"] for doc in script.load().values() for e in doc["entries"]}
    assert all(len(r) == 4 for r in tour.rows(tour.DEBUG / "flows.tsv"))
    assert all(i in ids for job in tour.jobs().values() for i in job["needs"])
    whole = (tour.DEBUG / "scenes.lua").read_text(encoding="utf-8")
    for name in ("title", "flow_buy", "flow_room", "flow_picture_5"):
        assert f"  {name} = " in tour.scene_source(name) and len(tour.scene_source(name)) < len(whole)


def test_viewer_resolves_ids(src):
    assert [i for i, _ in src.resolve("eve_rabi_a01:1-3")] == [f"eve_rabi_a01:{n}" for n in (1, 2, 3)]
    assert src.resolve("arm9:0208EE88")[0][1].decode("cp932") == "砂場"
    assert len(src.resolve("furo")) > 36 * 5
