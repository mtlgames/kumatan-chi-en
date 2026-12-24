"""The English engine and the text limits, without the emulator. The proof in the running game is tools/box_check.py."""
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import engine  # noqa: E402
import marker  # noqa: E402
import nftr  # noqa: E402
import script  # noqa: E402
from arm9text import Arm9Text  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")
SIGNS = "".join(map(chr, range(0x20, 0x7F))).replace("[", "").replace("]", "") + "".join(engine.CODES)


@pytest.fixture(scope="module")
def rom():
    return ndspy.rom.NintendoDSRom(build.ROM.read_bytes())


@pytest.fixture(scope="module")
def docs():
    return script.load()


def test_signs_encode_to_one_byte_and_back():
    raw = engine.encode(SIGNS)
    assert len(raw) == len(SIGNS) and engine.decode(raw) == SIGNS and not set(raw) & {0, 0x0A, 0x17}


def test_a_letters_ink_stays_inside_its_step(rom):
    """Else two letters touch, or the text log's width is not what the player sees."""
    part = nftr.Nftr(rom.getFileByName("data/kumafont.nftr"))
    engine.font(part)
    for c in range(0x21, 0x100):
        if c in part.map:
            g = part.map[c]
            bits = int.from_bytes(part.glyphs[g], "big") >> part.cell_size * 8 - part.cell_w * part.cell_h
            rows = [bits >> part.cell_w * y & (1 << part.cell_w) - 1 for y in range(part.cell_h)]
            ink = max(part.cell_w - next(x for x in range(part.cell_w) if r >> x & 1) for r in rows if r)
            assert ink < engine.advances()[c], chr(c)


def test_narrow_pairs_get_a_blank_pixel(rom):
    """ "I-I" read as an H, "listenin'!" as a quotation mark, and the note stood against the letter before it."""
    part = nftr.Nftr(rom.getFileByName("data/kumafont.nftr"))
    engine.font(part)
    for pair, plain in (("I-I", "a-a"), ("n'!", "n'n")):
        pads = [c for c in engine.encode(pair) if c in engine.PADS.values()]
        assert pads == [engine.PADS[1]] * (2 if pair == "I-I" else 1) and engine.decode(engine.encode(pair)) == pair
        assert not [c for c in engine.encode(plain) if c in engine.PADS.values()]
    for ch, blank in engine.APART.items():
        g = part.map[engine.CODES[ch]]
        bits = int.from_bytes(part.glyphs[g], "big") >> part.cell_size * 8 - part.cell_w * part.cell_h
        for x in range(blank):  # its first columns are empty
            assert not any(bits >> part.cell_w * y + part.cell_w - 1 - x & 1 for y in range(part.cell_h))
    zero, letter = (part.glyphs[part.map[ord(c)]] for c in "0O")
    assert zero != letter


def test_centring_is_even():
    raw = engine.encode("Hi[n]Hello there", 208)
    for line in raw.split(b"\n"):
        text = line.lstrip(bytes(engine.PADS.values()))
        left = engine.width(line) - engine.width(text)
        assert abs(left - (208 - left - engine.width(text))) <= 1


def test_the_original_fits_the_boxes(docs):
    """The limits hold for all 11,991 Japanese texts, but for one name the original cuts off too."""
    assert [i for i, _ in script.misfits(docs, "jp")] == ["arm9:02094D08"]


def test_misfits_are_found():
    def why(text, box):
        return [w for _, w in script.misfits({"x": {"entries": [{"id": "a", "en": text, "box": box}]}})]
    assert why("Fits", "row") == [] and why("Two[n]lines", "bubble") == []
    assert "px" in why("W" * 12, "row")[0] and "lines" in why("a[n]b", "row")[0]
    assert "bytes" in why("i" * 64, "news")[0] and "more than once" in why("%1 %1", "bubble")[0]


def test_every_pointer_leads_to_its_text(rom, docs):
    """All arm9 strings changed at once and mostly longer: each pointer of the build finds the right one."""
    limits, want = script.boxes(), {}
    for doc in docs.values():
        for e in doc["entries"]:
            if e["id"].startswith("arm9:") and e.get("box"):
                want[int(e["id"][5:], 16)] = marker.marker(e, limits[e["box"]])
    text = Arm9Text(rom.arm9)
    text.strings |= want
    arm9 = engine.patch(text)
    read = engine.ram(arm9)
    assert engine.patched(arm9) and not engine.patched(rom.arm9) and len(want) > 4900
    wrong = [f"{a:08X}" for a, s in text.strings.items() for r in text.refs[a]
             if read(struct.unpack_from("<I", arm9, r - engine.BASE)[0]) != s]
    assert not wrong


def test_markers_fill_their_box(docs):
    limits = script.boxes()
    for doc in docs.values():
        for e in doc["entries"]:
            if e.get("box") and e.get("kind") != "piece":
                box, raw = limits[e["box"]], marker.marker(e, limits[e["box"]])
                assert [engine.width(ln) for ln in raw.split(b"\n")] == [box["px"]] * box["lines"], e["id"]
