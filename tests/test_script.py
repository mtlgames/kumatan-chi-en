"""script/ holds every text of the original ROM, and the build puts each one back where it came from."""
import copy
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import parts  # noqa: E402
import script  # noqa: E402
from arm9text import BASE, RANGE, TEXT, Arm9Text  # noqa: E402
from kds import Kds  # noqa: E402
from nitro import Banner  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")

# Two-byte text the game uses but nobody translates: digits for a number drawn full-width, and blanks (docs/re/text.md).
NOT_IN_RANGE = {0x02079344: "０１２３４５６７８９", 0x0208A3D8: "\u3000"}
DATA = (0x02070000, RANGE[1])  # tables and strings; before it is code, after it the ITCM code
# Areas with only class names, heap names and error messages of the C++ library and the engine, read by hand.
LIBRARY = [(0x0208E3E4, 0x0208EE78), (0x02093720, 0x02094718), (0x02094E6C, 0x020952A0)]
LATIN_NAME = re.compile(rb"[\w/]*\.\w{3,4}|(food|item|ath)\d\d|obj_\d{3}[a-h]|reform\d\d[ab]|gui_\w+|EVE_|_|"
                        rb"Memory allocation failure|"
                        rb"[NLX]%\d?d|%dE|(%0?\d?d|\?+)([/: ]+(%\d?d|\?\?))+|"  # numbers and dates
                        rb"\n\n")  # blank lines of the staff roll


@pytest.fixture(scope="module")
def orig():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def rom(orig):
    return ndspy.rom.NintendoDSRom(orig)


@pytest.fixture(scope="module")
def docs(orig):
    return script.extract(orig)


def entries(docs):
    return [e for doc in docs.values() for e in doc["entries"]]


def test_committed_script_matches_the_rom(docs):
    """Same files, ids, order and Japanese; only the English and added fields may differ."""
    saved = script.load()
    assert set(saved) == set(docs)
    for path, doc in docs.items():
        assert [(e["id"], e["jp"]) for e in saved[path]["entries"]] == [(e["id"], e["jp"]) for e in doc["entries"]], path


def test_every_string_roundtrips(rom, docs):
    """encode(decode(bytes)) == bytes, every string has exactly one entry, and no entry is made up."""
    want = {}
    for _, path, data in parts.files(rom):
        if path.endswith(".kds"):
            want |= {f"{path.split('/')[-1][:-4]}:{i}": s for i, s in enumerate(Kds(data).strings)}
    assert len(want) == 7016
    text = Arm9Text(rom.arm9)
    assert len(text.strings) == 4980
    want |= {f"arm9:{a:08X}": s for a, s in text.strings.items()}
    got = {e["id"]: script.encode(e["jp"]) for e in entries(docs) if e["id"] != "banner"}
    assert len(entries(docs)) == len(got) + 1 == 11997
    assert got == want


def test_japanese_written_back_as_english_gives_the_original_image(orig, docs):
    """The whole way: dump, load, edit, build."""
    same = copy.deepcopy(docs)
    for e in entries(same):
        e["en"] = e["jp"]
    identical = build.build(orig, script.editor(same)) == orig
    assert identical


def test_english_reaches_its_place(rom, docs):
    changed = copy.deepcopy(docs)
    new = {"eve_rabi_a01:3": "Two[n]lines", "arm9:0208EE90": "Milk", "banner": "Kumatanchi[n]Dimple"}
    for e in entries(changed):
        e["en"] = new.get(e["id"], "")
    edit = script.editor(changed)
    event = Kds(bytes(rom.getFileByName("data/eve_rabi_a01.kds")))
    before = list(event.strings)
    edit("data/eve_rabi_a01.kds", event)
    assert event.strings == before[:3] + [b"Two\nlines"] + before[4:]
    text = Arm9Text(rom.arm9)
    edit("arm9", text)
    assert {a: s for a, s in text.strings.items() if s != text.orig[a]} == {0x0208EE90: b"Milk"}
    banner = Banner(rom.iconBanner)
    edit("banner", banner)
    assert set(banner.titles) == {"Kumatanchi\nDimple"}


def test_dump_keeps_english(docs):
    old = copy.deepcopy(docs)
    first = old["arm9/items.json"]["entries"][0]
    first |= {"en": "Water", "notes": "kept"}
    assert script.merge(copy.deepcopy(docs), old)["arm9/items.json"]["entries"][0] == first
    first["jp"] = "別"
    with pytest.raises(ValueError, match="other Japanese"):
        script.merge(copy.deepcopy(docs), old)
    first["id"] = "arm9:gone"
    with pytest.raises(ValueError, match="no place left"):
        script.merge(copy.deepcopy(docs), old)


def test_speakers_and_kinds(docs):
    lines = {e["id"]: e for e in entries(docs)}
    assert all("speaker" in e or e.get("kind") == "title" for i, e in lines.items() if i.startswith("eve_"))
    assert {e["id"]: e["speaker"] for e in entries(docs) if e["id"] in ("eve_furo_a01:1", "eve_furo_a01:3")} == {
        "eve_furo_a01:1": "rabitan", "eve_furo_a01:3": "kumatan"}
    variants = [e["kind"] for e in entries(docs) if e.get("kind", "").startswith("variant")]
    assert variants == [f"variant {n}" for n in (1, 2, 3, 4, 5)] * 36
    items = docs["arm9/items.json"]["entries"]
    assert (items[0]["kind"], items[1]["kind"]) == ("name", "description")
    refs = Arm9Text(ndspy.rom.NintendoDSRom(build.ROM.read_bytes()).arm9).refs
    assert {(min(refs[int(e["id"][5:], 16)]) - script.ITEMS) % script.ITEM_SIZE for e in items} == {0, 4}


# ---- coverage: is there text the extraction doesn't know? ----

def slots(arm9):
    text = Arm9Text(arm9)
    covered = bytearray(len(arm9))
    for a, room in text.room.items():
        covered[a - BASE:a - BASE + room] = b"\1" * room
    return covered


def pointed(arm9):
    """{address: string} for every pointer word into arm9 that leads to printable bytes ending in NUL."""
    out = {}
    for v, in struct.iter_unpack("<I", arm9[:len(arm9) & ~3]):
        if BASE <= v < BASE + len(arm9) and v not in out:
            s = arm9[v - BASE:arm9.index(b"\0", v - BASE)]
            if s:
                out[v] = s
    return out


def is_japanese(raw, glyphs):
    """Decodes, and every two-byte character has a glyph in the game's font: numbers rarely pass that."""
    try:
        text = raw.decode("cp932")
    except UnicodeDecodeError:
        return False
    wide = [c for c in text if ord(c) > 0x7F]
    return bool(wide) and all(c == "\u3000" or int.from_bytes(c.encode("cp932"), "big") in glyphs for c in wide) and all(
        c >= " " or c == "\n" for c in text)


@pytest.fixture(scope="module")
def glyphs(rom):
    import nftr
    data = next(d for _, p, d in parts.files(rom) if p.lower().endswith("/kumafont.nftr"))
    return nftr.Nftr(data).map


def test_every_pointer_to_japanese_is_known(rom, glyphs):
    """Any pointer word in arm9, aligned or not, to text the font can draw: all are entries but the listed ones."""
    arm9 = bytes(rom.arm9)
    known = Arm9Text(arm9).strings
    found = {a: s.decode("cp932") for a, s in pointed(arm9).items() if a not in known and is_japanese(s, glyphs)}
    assert found == NOT_IN_RANGE


def test_no_japanese_without_a_pointer(rom, glyphs):
    """Runs of text anywhere in arm9 and arm7, read without looking at pointers. One character is too little to tell
    (the pointer test covers those), and instructions happen to read as two."""
    pattern = re.compile(TEXT.pattern + rb"\0")
    for name, data, covered in (("arm9", bytes(rom.arm9), slots(rom.arm9)), ("arm7", bytes(rom.arm7), None)):
        left = {}
        for m in pattern.finditer(data):
            s = m[0][:-1]
            if not (covered and covered[m.end() - 2]) and is_japanese(s, glyphs):
                code = name == "arm7" or not DATA[0] <= BASE + m.start() < DATA[1]
                if sum(ord(c) > 0x7F for c in s.decode("cp932")) >= (3 if code else 2):
                    left[BASE + m.start()] = s.decode("cp932")
        want = {a: s for a, s in NOT_IN_RANGE.items() if len(s) > 1} if name == "arm9" else {}
        assert left == want, name


def test_latin_strings_are_not_labels(rom):
    """Strings of ASCII only are no entries: outside the library's area each one is a file, a picture or a format."""
    latin = {a: s for a, s in pointed(bytes(rom.arm9)).items()
             if RANGE[0] <= a < RANGE[1] and re.fullmatch(rb"[ -~\n]+", s)}
    assert len(latin) > 400
    assert not {hex(a): s for a, s in latin.items()
                if not any(lo <= a < hi for lo, hi in LIBRARY) and not LATIN_NAME.fullmatch(s)}


def test_other_files_hold_no_text(rom):
    """Three kana in a row outside the scripts: only in tile maps and tiles, where the numbers just look like kana."""
    kana = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81\x5b){3}")
    hits = {path.rsplit(".")[-1].lower() for _, path, data in parts.files(rom)
            if not path.endswith(".kds") and kana.search(data)}
    assert hits <= {"nscr", "ncgr"}
