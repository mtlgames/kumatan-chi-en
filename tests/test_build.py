"""The ROM container: unpacking and repacking with no edits gives the original image back."""
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import ndsrom  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")


def test_container_identity():
    orig = build.ROM.read_bytes()
    assert ndsrom.save(ndspy.rom.NintendoDSRom(orig), orig) == orig
