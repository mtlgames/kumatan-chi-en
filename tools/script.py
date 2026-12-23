"""script.py: every text of the game in script/ (Japanese beside English), and the way back into the build.

    python -X utf8 tools/script.py dump    write script/ from the original ROM; English already there stays

script/events/<name>.json   one event script each, in story order; id eve_rabi_a01:3 = string 3 of that file
script/arm9/<group>.json    the strings inside arm9 by table, in table order; id arm9:0208EE88 = its address
script/banner.json          the title in the DS menu; id banner

An entry has id, jp, en ("" until translated) and, where the game tells, speaker and kind. [n] is a line break and %1
the player's name. The ids also work in tools/view.py, except the banner's."""
import json
import sys
from pathlib import Path

import ndspy.rom

import build
import parts
from arm9text import Arm9Text
from kds import Kds
from nitro import Banner

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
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
    titles = 0 if stem.startswith("eve_sumo") else 1
    out = [entry(f"{stem}:0", kds.strings[0], kind="title")] if titles else []
    slots, variant = {}, 0
    for who, op, value in kds.cmds:
        if op == SET_ACTOR:
            slots[who >> 4] = value
        if op not in TEXT_OPS:
            continue
        fields = {"speaker": ACTORS[slots[who >> 4]]}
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
        out[name].append(entry(f"arm9:{a:08X}", text.strings[a], **(extra(ref) if extra else {})))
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


def editor(docs):
    """The edit(name, part) for build.build(): puts every non-empty English text in its place."""
    english = {e["id"]: e["en"] for doc in docs.values() for e in doc["entries"] if e["en"]}

    def edit(name, part):
        if name == "banner":
            if "banner" in english:
                part.titles = [english["banner"].replace(NEWLINE, "\n")] * len(part.titles)
        elif name == "arm9":
            for a in part.strings:
                if en := english.get(f"arm9:{a:08X}"):
                    part.strings[a] = encode(en)
        elif isinstance(part, Kds):
            stem = name.split("/")[-1][:-4]
            for i in range(len(part.strings)):
                if en := english.get(f"{stem}:{i}"):
                    part.strings[i] = encode(en)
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
