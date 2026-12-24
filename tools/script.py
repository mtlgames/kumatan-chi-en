"""script.py: every text of the game in script/ (Japanese beside English), and the way back into the build.

    python -X utf8 tools/script.py dump    write script/ from the original ROM; English already there stays

script/events/<name>.json   one event script each, in story order; id eve_rabi_a01:3 = string 3 of that file
script/arm9/<group>.json    the strings inside arm9 by table, in table order; id arm9:0208EE88 = its address
script/banner.json          the title in the DS menu; id banner

An entry has id, jp, en ("" until translated), box (where it is drawn: docs/boxes.tsv has the limits) and, where the
game tells, speaker and kind. [n] is a line break and %1 the player's name. kind "piece": joined with a number or a name
in the game; "not text": digits and blanks the code uses, never to be changed. The ids also work in tools/view.py, except the banner's."""
import functools
import json
import sys
from pathlib import Path

import ndspy.rom

import build
import engine
import parts
from arm9text import Arm9Text
from kds import Kds
from nitro import Banner

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BOXES = ROOT / "docs" / "boxes.tsv"
NEWLINE = "[n]"

# Event scripts: op 06 puts an actor into a slot, and the text ops name the slot (docs/re/text.md).
SET_ACTOR, NARRATION, VARIANT = 0x06, 0x10, 0x16
TEXT_OPS = {0x09, 0x0F, NARRATION, VARIANT}
ACTORS = {0: "kumatan", 1: "rabitan", 2: "nekokun", 3: "tora", 4: "ushi", 5: "saruji", 6: "maguro", 7: "chibi-chobi",
          8: "encho", 9: "sumomo", 17: "kumatan"}  # 17: Kumatan heard but not shown (prologue, her letter)

LESSONS = 0x0208ABEC  # rows of 12 bytes: friend's line, second line, picture; 3 rows a lesson, 36 lessons a friend
FRIENDS = ("rabitan", "tora", "ushi", "nekokun", "saruji")
AUDIENCE = 0x02087970  # first shout from the audience; the lines before it are Kumatan's
ITEMS, ITEM_SIZE = 0x020753C4, 0x28


def item(ref):
    return {"kind": "name" if (ref - ITEMS) % ITEM_SIZE == 0 else "description"}


def lesson(ref):
    row, col = divmod((ref - LESSONS) // 4, 3)
    friend = FRIENDS[row // 108]
    return {"speaker": "kumatan" if col == 1 and row % 3 < 2 else friend}


def show(ref):
    return {"speaker": "kumatan" if ref < AUDIENCE else "audience"}


# (first, end, group, extra fields): where the first pointer to a string lies says which table it belongs to
GROUPS = [
    (0x02000000, 0x02064558, "system", None),
    (0x02064558, 0x02064710, "ticker", None),  # news ticker: some lines are joined from pieces around a number
    (0x02064710, 0x02070450, "system", None),
    (ITEMS, 0x0207802C, "items", item),
    (0x020878C4, 0x02087CF0, "show", show),
    (LESSONS, 0x0208C538, "lessons", lesson),
    (0x0208C5B8, 0x0208C6C8, "shop", None),
    (0x02094D20, 0x02094E6C, "tricks", None),
    (0x020A7DE0, 0x020ACB6C, "thoughts", lambda ref: {"speaker": "kumatan"}),
    (0x020AD08C, 0x020AEAAC, "extras", None),
    (0x020B43E0, 0x020B4644, "furniture", None),
    (0x020B6B28, 0x020B6C9C, "credits", None),
]


# The box a text is drawn in (limits: docs/boxes.tsv), seen with tools/debug/textlog.lua or read from the code.
BOX_OF_GROUP = {"items": "row", "lessons": "bubble", "thoughts": "bubble", "tricks": "row", "extras": "row",
                "furniture": "row", "credits": "credits", "ticker": "news", "system": "row", "shop": "shop"}
BOX_OF_ID = {
    0x020AD068: "choice", 0x020AD06C: "choice", 0x020B3E90: "choice", 0x020B3E94: "choice",  # screen, sex
    0x020AD070: "audio", 0x020AD07C: "audio", 0x020AEB88: "caption", 0x020B5F48: "owned",
    0x02094718: "bubble", 0x0209472C: "bubble", 0x02094744: "bubble",
    0x0208D778: "sign", 0x0208D720: "sign",
    **dict.fromkeys((0x0208D060, 0x0208D040, 0x0208CFCC, 0x0208D120, 0x0208D0C0, 0x020B471C, 0x0208D100), "popup"),
    **dict.fromkeys((0x0208CFDC, 0x0208CFB0, 0x0208CFC0, 0x0208CFB8), "price"),
}
# Rows of full-width digits and a blank that the code picks from by position: no text (docs/re/text.md, Traps).
NOT_TEXT = {0x020941B4, 0x020941E0, 0x020942D0, 0x020B5F44, 0x020B50A0}
# Pieces the game joins with a number or a name between them: the news line, and the shop's price for photos.
PIECES = {0x020B483C, 0x020B4840, 0x020B484C, 0x020B4858, 0x020B4868, 0x020B4874, 0x020B495C, 0x020B4960, 0x020B496C,
          0x020B4978, 0x020B4988, 0x020B4994, 0x020B4A44, 0x020B4A50, 0x020B4A7C, 0x020B4A84, 0x020B4BA4, 0x020B4BAC,
          0x020B4CC8, 0x020B4CD4, 0x020B4D04, 0x020B4D0C, 0x0208CFDC, 0x0208CFB0, 0x0208CFC0, 0x0208CFB8, 0x020941CC,
          0x020941F8}


def arm9_box(a, group, jp, e):
    """{box, kind} of an arm9 string."""
    if a in NOT_TEXT:
        return {"kind": "not text"}
    out = {"kind": "piece"} if a in PIECES else {}
    if a in BOX_OF_ID:
        return {"box": BOX_OF_ID[a], **out}
    if group == "show":
        return {"box": "shout" if e["speaker"] == "audience" else "bubble"}
    if group == "items":
        return {"box": "row" if e["kind"] == "name" else "description"}
    if "■" in jp and (group == "extras" or group == "system" and jp.startswith("\u3000")):
        return {"box": "sign"}
    if group == "system" and NEWLINE in jp:
        return {"box": "popup"}
    if group == "shop" and NEWLINE not in jp and not jp.startswith(("選択", "この")):
        return {"box": "row"}  # the topics of the tutorials
    return {"box": BOX_OF_GROUP[group], **out}


def decode(raw):
    text = raw.decode("cp932")
    if "[" in text or text.encode("cp932") != raw:
        raise ValueError(f"cannot write {raw!r} as text")
    return text.replace("\n", NEWLINE)


def encode(text):
    raw = text.replace(NEWLINE, "\n")
    if "[" in raw:
        raise ValueError(f"unknown code in {text!r}")
    return raw.encode("cp932")


def entry(ident, raw, **fields):
    return {"id": ident, **fields, "jp": decode(raw), "en": ""}


def event(stem, kds):
    """The entries of one event script."""
    shop = stem.startswith("eve_sumo")  # Sumomo's talk in the shop: no title, and her own bubble
    out = [] if shop else [entry(f"{stem}:0", kds.strings[0], kind="title", box="title")]
    slots, variant = {}, 0
    for who, op, value in kds.cmds:
        if op == SET_ACTOR:
            slots[who >> 4] = value
        if op not in TEXT_OPS:
            continue
        fields = {"speaker": ACTORS[slots[who >> 4]], "box": "shop" if shop else "bubble"}
        if op == NARRATION:
            fields["kind"] = "narration"
        elif op == VARIANT:  # the game shows one of the five, for a popularity from very good to bad
            variant = variant % 5 + 1
            fields["kind"] = f"variant {variant}"
        out.append(entry(f"{stem}:{len(out)}", kds.strings[len(out)], **fields))
    if len(out) != len(kds.strings):
        raise ValueError(f"{stem}: {len(kds.strings)} strings, the commands use {len(out)}")
    return out


def arm9(text):
    """{group: entries}, each group in the order of its table."""
    out = {name: [] for _, _, name, _ in GROUPS}
    for ref, a in sorted((min(refs), a) for a, refs in text.refs.items()):
        hits = [(name, extra) for lo, hi, name, extra in GROUPS if lo <= ref < hi]
        if len(hits) != 1:
            raise ValueError(f"{a:08X}: no single group for the pointer at {ref:08X}")
        name, extra = hits[0]
        fields = extra(ref) if extra else {}
        fields |= arm9_box(a, name, decode(text.strings[a]), fields)
        out[name].append(entry(f"arm9:{a:08X}", text.strings[a], **fields))
    return out


def extract(orig):
    """{path under script/: document} for the whole ROM image, all English empty."""
    rom, out = ndspy.rom.NintendoDSRom(orig), {}
    for _, path, data in parts.files(rom):
        if path.endswith(".kds"):
            stem = path.split("/")[-1][:-4]
            out[f"events/{stem}.json"] = {"entries": event(stem, Kds(data))}
    for group, entries in arm9(Arm9Text(rom.arm9)).items():
        out[f"arm9/{group}.json"] = {"entries": entries}
    title = Banner(rom.iconBanner).titles[0]
    out["banner.json"] = {"entries": [{"id": "banner", "jp": title.replace("\n", NEWLINE), "en": ""}]}
    return out


def load(folder=SCRIPT):
    """{path under script/: document}, the committed script."""
    return {p.relative_to(folder).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(folder.rglob("*.json"))}


def merge(new, old):
    """new with the English and any extra fields of old. English whose id or Japanese is gone is an error, not a loss."""
    known = {e["id"]: e for doc in old.values() for e in doc["entries"]}
    for doc in new.values():
        for i, e in enumerate(doc["entries"]):
            was = known.pop(e["id"], None)
            if was and was["en"] and was["jp"] != e["jp"]:
                raise ValueError(f"{e['id']}: translated from other Japanese")
            if was:
                doc["entries"][i] = {**was, **e, "en": was["en"]}
    if lost := [i for i, e in known.items() if e["en"]]:
        raise ValueError(f"no place left for the English of {lost[:8]}")
    return new


@functools.lru_cache
def boxes():
    """{box name: {px, lines, centre}} from docs/boxes.tsv: line_max is px, the note starts with "lines=N" and, for a
    text the game does not centre itself but the Japanese does by hand, "centre"."""
    out = {}
    for line in BOXES.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _, px, _, note = line.split("\t")
            words = note.split(";")[0].split()
            out[name] = {"px": int(px), "lines": int(words[0].removeprefix("lines=")), "centre": "centre" in words}
    return out


def misfits(docs, key="en"):
    """[(id, why)] of the texts that do not fit their box, in pixels, lines or bytes. key "jp" measures the original."""
    limits, bad = boxes(), []
    for doc in docs.values():
        for e in doc["entries"]:
            text = e[key]
            if not text or not e.get("box"):
                continue
            box, raw = limits[e["box"]], engine.encode(text.rstrip("\u3000"))
            px, lines = engine.width(raw), raw.removesuffix(b"\n").count(b"\n") + 1
            size = len(engine.encode(text, box["px"] if box["centre"] else 0).replace(b"%1", engine.LONGEST_NAME))
            most = engine.TICKER_MAX if e["box"] == "news" else engine.TEXT_MAX
            why = [f"{px} px, the box has {box['px']}"] * (px > box["px"])
            why += [f"{lines} lines, the box has {box['lines']}"] * (lines > box["lines"])
            why += [f"{size} bytes, the game takes {most}"] * (size > most)
            why += ["%1 more than once"] * (text.count("%1") > 1)
            if why:
                bad.append((e["id"], "; ".join(why)))
    return bad


def editor(docs, english=False, raw=None):
    """The edit(name, part) for build.build(): puts every non-empty English text in its place. english: encoded for the
    engine of a real build (one-byte signs, centred lines), else as plain cp932. raw: {id: bytes} to use as they are."""
    limits = boxes() if english and BOXES.is_file() else {}

    def data(e):
        if not english:
            return encode(e["en"])
        box = limits.get(e.get("box"))
        return engine.encode(e["en"], box["px"] if box and box["centre"] else 0)
    banner = next((e["en"] for doc in docs.values() for e in doc["entries"] if e["id"] == "banner"), "")
    texts = {e["id"]: data(e) for doc in docs.values() for e in doc["entries"] if e["en"] and e["id"] != "banner"}
    texts |= raw or {}
    for i, s in texts.items():
        if english and len(s) > engine.TEXT_MAX:
            raise ValueError(f"{i}: {len(s)} bytes, a window holds {engine.TEXT_MAX}")

    def edit(name, part):
        if name == "banner":
            if banner:
                part.titles = [banner.replace(NEWLINE, "\n")] * len(part.titles)
        elif name == "arm9":
            for a in part.strings:
                if (s := texts.get(f"arm9:{a:08X}")) is not None:
                    part.strings[a] = s
        elif isinstance(part, Kds):
            stem = name.split("/")[-1][:-4]
            for i in range(len(part.strings)):
                if (s := texts.get(f"{stem}:{i}")) is not None:
                    part.strings[i] = s
    return edit


def main():
    if sys.argv[1:] != ["dump"]:
        print(__doc__)
        return 2
    docs = merge(extract(build.ROM.read_bytes()), load())
    for path, doc in docs.items():
        p = SCRIPT / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    entries = [e for doc in docs.values() for e in doc["entries"]]
    print(f"{len(docs)} files, {len(entries)} texts, {sum(bool(e['en']) for e in entries)} in English")
    return 0


if __name__ == "__main__":
    sys.exit(main())
