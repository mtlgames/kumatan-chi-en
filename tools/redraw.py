"""redraw.py: the text that the game has as pictures, in English.

  python -X utf8 tools/redraw.py OUTDIR [NAME]   original and English of every changed picture, one above the other

editor(files) gives build.py an edit(name, part) hook. files: {file name in small letters: original bytes}. Nothing drawn
here is stored in the repo: every picture is made at build time from the original and the English in gfx/*.tsv.

The menu labels (this module) are sprites of their own over empty button frames, so the Japanese ones are taken out of
the cells and new ones, as wide as the English needs, get the freed tiles. Signs and textures are drawn by the modules in
PAINTERS: each has paint(files) -> {file name: new part}, with the helpers below."""
import csv
import importlib
import sys
from pathlib import Path

import numpy as np

from nitro import Ncer, Ncgr, Nclr

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "gfx" / "labels.tsv"
FONT = ROOT / "fonts" / "label.txt"
TINY = ROOT / "fonts" / "tiny.txt"
PAINTERS = ["signs", "textures"]
UNIT = 256  # pixels per tile number: the sprite banks count in steps of four 4 bpp tiles
SHAPES = {(8, 8): (0, 0), (16, 16): (0, 1), (32, 32): (0, 2), (64, 64): (0, 3), (16, 8): (1, 0), (32, 8): (1, 1),
          (32, 16): (1, 2), (64, 32): (1, 3), (8, 16): (2, 0), (8, 32): (2, 1), (16, 32): (2, 2), (32, 64): (2, 3)}
SIZES = {v: k for k, v in SHAPES.items()}


# --- lettering -------------------------------------------------------------------------------------------------------
def load_font(path=FONT):
    """{character: (first row, mask)}"""
    glyphs, char, top, rows = {}, None, 0, []
    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith(";") and not char:
            continue
        if not line.strip():
            if char:
                if len({len(r) for r in rows}) != 1:
                    raise ValueError(f"label font: rows of {char!r} differ in width")
                glyphs[char] = (top, np.array([[c == "#" for c in r] for r in rows]))
            char, rows = None, []
        elif char is None:
            char, top = line[0], int(line[2:])
        else:
            rows.append(line)
    return glyphs


GLYPHS = load_font()


def letters(text, font=None, bold=False, gap=1, blank=3):
    """Mask of one line, 11 rows: capitals in rows 0-8, tails below. bold: strokes two pixels wide."""
    parts = []
    for ch in text:
        if ch == " ":
            parts.append(np.zeros((11, blank), bool))
            continue
        top, g = (font or GLYPHS)[ch]
        if bold and ch in "mwMW":  # three strokes side by side: double each instead of filling the gaps
            g = np.repeat(g, (2, 1, 2, 1, 2), axis=1)
        wide = bold and ch not in "mwMW"
        m = np.zeros((11, g.shape[1] + wide + gap), bool)
        m[top:top + g.shape[0], :g.shape[1]] = g
        if wide:
            m[top:top + g.shape[0], 1:g.shape[1] + 1] |= g
        parts.append(m)
    return np.concatenate(parts, axis=1)[:, :-gap]


def grow(mask, diagonal=True):
    """The mask and the pixels around it; the array must have room."""
    out = mask.copy()
    for axis in (0, 1):
        src = out if diagonal else mask
        a = np.roll(src, 1, axis) | np.roll(src, -1, axis)
        out = out | a
    return out


# --- sprite banks ----------------------------------------------------------------------------------------------------
class Sprite:
    """One sprite of a cell. art: new pixels (rows of palette numbers), or None while it still uses the file's tiles."""

    def __init__(self, attrs, art=None):
        a0, a1, self.a2 = attrs
        self.w, self.h = SIZES[a0 >> 14, a1 >> 14]
        self.x, self.y = a1 & 0x1FF, a0 & 0xFF
        self.x -= 512 * (self.x > 255)
        self.y -= 256 * (self.y > 127)
        self.a0, self.a1, self.art = a0 & 0x3F00, a1 & 0x3E00, art

    @property
    def tile(self):
        return self.a2 & 0x3FF

    @property
    def palette(self):
        return self.a2 >> 12

    @property
    def units(self):
        return range(self.tile, self.tile + -(-self.w * self.h // UNIT))

    def like(self, x, y, art):
        """A new sprite with this one's palette and priority."""
        new = Sprite((self.a0, self.a1 & 0x0E00, self.a2), art)
        new.h, new.w = art.shape
        new.x, new.y = x, y
        return new

    def attrs(self):
        shape, size = SHAPES[self.w, self.h]
        return (self.a0 | self.y & 0xFF | shape << 14, self.a1 | self.x & 0x1FF | size << 14, self.a2)


def to_tiles(art):
    h, w = art.shape
    return art.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1)


def from_tiles(px, w, h):
    return px[:w * h].reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)


class Bank:
    """A cell bank with its tiles. Sprites with new art get tiles in save(), from those that no cell uses any more."""

    def __init__(self, files, name):
        self.name = name
        self.ncer, self.ncgr = Ncer(files[name + ".ncer"]), Ncgr(files[name + ".ncgr"])
        self.px = np.frombuffer(self.ncgr.pixels(), np.uint8).copy()
        self.cells = [[Sprite(s) for s in sprites] for _, sprites in self.ncer.cells]
        self.before = self.used()

    def used(self):
        return {u for c in self.cells for s in c if s.art is None for u in s.units}

    def art(self, sprite):
        return from_tiles(self.px[sprite.tile * UNIT:], sprite.w, sprite.h).copy()

    def put(self, sprite, art):
        """New pixels in the sprite's own tiles: every cell that uses them changes."""
        self.px[sprite.tile * UNIT:sprite.tile * UNIT + art.size] = to_tiles(art)

    def swap(self, cell, old, runs):
        """Take the sprites `old` out of a cell and put runs [(x, y, art)] in their place."""
        sprites = self.cells[cell]
        at, model = sprites.index(old[0]), old[0]
        keep = [s for s in sprites if s not in old]
        new = [s for x, y, art in runs for s in cut(model, x, y, art)]
        self.cells[cell] = keep[:at] + new + keep[at:]

    def save(self):
        """{file name: part} with the changes."""
        used = self.used()
        free = sorted(self.before - used)
        place = {}
        for art in {to_tiles(s.art).tobytes(): None for c in self.cells for s in c if s.art is not None}:
            need = -(-len(art) // UNIT)
            at = next((u for u in free if all(u + i in free for i in range(need))), None)
            if at is None:
                raise ValueError(f"{self.name}: no tiles left for the English labels")
            free = [u for u in free if not at <= u < at + need]
            place[art] = at
            self.px[at * UNIT:at * UNIT + len(art)] = np.frombuffer(art, np.uint8)
        for c in self.cells:
            for s in c:
                if s.art is not None:
                    s.a2 = s.a2 & 0xFC00 | place[to_tiles(s.art).tobytes()]
                    s.art = None
        self.spare = len(free)
        for cell, sprites in zip(self.ncer.cells, self.cells):
            cell[1] = [s.attrs() for s in sprites]
        self.ncgr.set_pixels(self.px.tobytes())
        return {self.name + ".ncer": self.ncer, self.name + ".ncgr": self.ncgr}


def cut(model, x, y, art):
    """Sprites like `model` that show a 16 rows high picture: 32x16 pieces, then one of 16x16."""
    out, at = [], 0
    while at < art.shape[1]:
        w = 32 if art.shape[1] - at >= 32 else 16
        out.append(model.like(x + at, y, art[:, at:at + w]))
        at += w
    return out


def plate(mask, ink, top=3, width=0):
    """The mask in one colour, centred on an empty 16 rows high picture whose width is a multiple of 16."""
    w = -(-max(mask.shape[1], width) // 16) * 16
    art = np.zeros((16, w), np.uint8)
    x = (w - mask.shape[1]) // 2
    art[top:top + mask.shape[0], x:x + mask.shape[1]][mask] = ink
    return art


# --- menu labels -----------------------------------------------------------------------------------------------------
def rows(path=LABELS):
    with open(path, encoding="utf-8", newline="") as f:
        return [(r["kind"], int(r["cell"]), r["en"]) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]


def middle(sprites):
    return (min(s.x for s in sprites) + max(s.x + s.w for s in sprites)) // 2


def centred(bank, cell, old, mask, ink, mid=None):
    art = plate(mask, ink)
    bank.swap(cell, old, [((middle(old) if mid is None else mid) - art.shape[1] // 2, old[0].y, art)])


def button(bank, cell, text):
    """Nine cells: a round frame, four widths, then the states. The text sprites are the ones with palette 1."""
    for c in range(cell, cell + 9):
        old = [s for s in bank.cells[c] if s.palette == 1]
        if c == cell and old:
            bank.swap(c, old, [])
        elif c > cell:
            centred(bank, c, old, letters(text), 1, 48)


def done(bank, cell, text):
    """Five cells: a round frame, 80 pixels wide, then three widths with paws at both ends."""
    for c in range(cell, cell + 5):
        old = [s for s in bank.cells[c] if s.h == 16 and s.tile != 145]
        if c == cell:
            bank.swap(c, old, [])
        else:
            centred(bank, c, old, letters(text), 2, 64)


def tag(bank, cell, text):
    """A pill of 64x16 whose two sprites hold frame and text: the frame's clean end is stretched over the old text."""
    left, right = sorted(bank.cells[cell], key=lambda s: s.x)
    art = np.concatenate((bank.art(left), bank.art(right)), axis=1)
    frame, inside = art[0, 32], np.bincount(art.ravel()).argmax()
    clean = tag_shape(bank)
    art = np.choose(clean, (0, frame, inside)).astype(np.uint8)
    mask = letters(text, blank=4)
    long = mask.shape[1] > 56  # its first letter would touch the round corner of the frame
    x, y = (64 - mask.shape[1]) // 2 + long, 3 + long
    ink = {82: 2, 83: 5, 85: 4, 87: 11}.get(cell, frame)
    art[y:y + 11, x:x + mask.shape[1]][mask] = ink
    bank.put(left, art[:, :32])
    bank.put(right, art[:, 32:])


def tag_shape(bank):
    """0 outside, 1 frame, 2 inside of a pill, from the ends of the keep tag before anything is drawn on it."""
    if not hasattr(bank, "pill"):
        left, right = sorted(bank.cells[81], key=lambda s: s.x)
        art = np.concatenate((bank.art(left), bank.art(right)), axis=1)
        role = np.where(art == 0, 0, np.where(art == 15, 2, 1))
        role[1:15, 8:56] = 2
        bank.pill = role
    return bank.pill


def value(bank, cell, text):
    old = bank.cells[cell][:]
    centred(bank, cell, old, letters(text), 1, 24)


def field(bank, cell, tile, text):
    """A field name of the status and profile pages: the sprites from tile number `tile` to the end of its row."""
    first = next(s for s in bank.cells[cell] if s.tile == tile)
    old = [s for s in bank.cells[cell] if s.y == first.y and s.palette == 1 and 0 <= s.x - first.x <= 32]
    centred(bank, cell, old, letters(text), 1)


def menu(bank, cell, text):
    """The five sizes of a main menu icon: white letters with a blue edge, 48x16 like the Japanese."""
    old = {s.tile for s in bank.cells[cell] if s.palette == 2}
    mask = np.pad(letters(text, bold=True), ((2, 3), (2, 2)))
    if mask.shape[1] > 48:
        mask = np.pad(letters(text, bold=True, gap=0), ((2, 3), (2, 2)))
    art = np.zeros((16, 48), np.uint8)
    x = (48 - mask.shape[1]) // 2
    part = art[:, x:x + mask.shape[1]]
    part[grow(mask)] = 6
    part[mask] = 10
    for c in range(cell, cell + 5):
        sprites = [s for s in bank.cells[c] if s.tile in old]
        bank.swap(c, sprites, [(min(s.x for s in sprites), sprites[0].y, art)])


NAMES = {"Kumatan": 1, "Rabitan": 5, "Neko-kun": 2, "Big Sis Tora": 8, "Big Sis Ushi": 6, "Sarujii": 1,
         "Chibi & Chobi": 1, "Maguro's": 2, "Video Letters": 8, "Prologue": 1, "Epilogue": 1, "Sumomo": 1, "&": 8}


def drama(bank, cell, text):
    """A list title between two paws. Each name is a sprite of its own, in the colour the Japanese one has."""
    old = [s for s in bank.cells[cell] if s.tile != 17]
    runs, left = [], text
    while left:
        name = next(n for n in sorted(NAMES, key=len, reverse=True) if left.startswith(n))
        runs.append((letters(name, gap=2, blank=4), NAMES[name] if len(old) and old[0].palette == 3 else 1))
        left = left[len(name):].lstrip()
    x = middle(bank.cells[cell]) - (sum(m.shape[1] for m, _ in runs) + 6 * (len(runs) - 1)) // 2
    out = []
    for mask, ink in runs:
        art = np.zeros((16, -(-mask.shape[1] // 16) * 16), np.uint8)
        art[3:14, :mask.shape[1]][mask] = ink
        out.append((x, old[0].y, art))
        x += mask.shape[1] + 6
    bank.swap(cell, old, out)


# --- single pictures -------------------------------------------------------------------------------------------------
def header(parts):
    """OKEIKO -> PRACTICE on the practice page, with the letters of the other pages' headers; the C is an O cut open."""
    cell = 9
    by_tile = {s.tile: s for c in range(4, 11) for s in parts.cells[c] if (s.w, s.h) == (16, 16)}
    paws = [s for s in parts.cells[cell] if s.tile == 42]
    old = [s for s in parts.cells[cell] if (s.w, s.h) == (16, 16)]
    art = {"P": 33, "R": 93, "A": 45, "T": 44, "I": 32, "E": 77}
    if len(paws) != 2 or len(old) != 8 or not set(art.values()) <= set(by_tile):
        raise ValueError("the practice header is not as expected")
    o = parts.art(by_tile[34])
    ground = np.bincount(o.ravel()).argmax()
    ys, xs = np.nonzero(o != ground)
    c = o.copy()
    c[ys.min() + 4:ys.max() - 3, (xs.min() + xs.max()) // 2 + 1:] = ground
    paw = parts.art(paws[0])
    runs = [paw] + [c if ch == "C" else parts.art(by_tile[art[ch]]) for ch in "PRACTICE"] + [paw]
    parts.swap(cell, old, [(-80 + 16 * i, old[0].y, a) for i, a in enumerate(runs)])
    parts.cells[cell].sort(key=lambda s: s.tile == 40)  # the plain strip goes under the wider word


def sold_out(parts):
    """The stamp over a shop row that is out of stock: its text runs uphill."""
    stamp = parts.cells[72][0]
    art = parts.art(stamp)
    ground = np.bincount(art[art > 0]).argmax()

    def top(x):
        return round(10.5 - (x - 4) * 0.07)
    for x in range(4, 60):
        art[top(x):top(x) + 12, x] = ground
    mask = letters("SOLD OUT", bold=True)[:9]
    left = (64 - mask.shape[1]) // 2 - 1
    for x in range(mask.shape[1]):
        column = art[top(left + x) + 1:top(left + x) + 10, left + x]
        column[mask[:, x]] = 4
    parts.put(stamp, art)


def yen(parts):
    old = parts.cells[119][0]
    was = parts.art(old)
    ink = np.bincount(was[was > 0]).argmax()
    art = np.zeros((8, 16), np.uint8)
    mask = letters("YEN", font=load_font(TINY))[:5]
    art[2:7, 1:1 + mask.shape[1]][mask] = ink
    new = old.like(old.x, old.y, art)
    parts.cells[119] = [new]


BADGE_LETTERS = {  # five rows each, like the game's own
    "R": "##.|#.#|##.|#.#|#.#", "E": "###|#..|###|#..|###", "M": "#####|#.#.#|#.#.#|#.#.#|#.#.#", "O": "###|#.#|#.#|#.#|###",
    "D": "##.|#.#|#.#|#.#|##.", "L": "#..|#..|#..|#..|###", "P": "####|#..#|####|#...|#...", "A": "####|#..#|####|#..#|#..#",
    "Y": "#.#|#.#|###|.#.|.#."}


def badges(parts):
    """The words on two icons of the lists, the game's own English, in the words of our menus: ATHLETIC, REFORM."""
    for cell, text in ((13, "PLAY"), (14, "REMODEL")):
        icon = parts.cells[cell][0]
        art = parts.art(icon)
        old = art[23:30]
        if (old == 5).sum() < 60 or (old == 6).sum() < 90:
            raise ValueError(f"icon {cell} has no badge")
        old[:, 1:] = 3
        old[0:6:2, 3:] = 4  # the stripes of the paper, as beside the shorter badges
        word = np.zeros((5, 0), bool)
        for ch in text:
            glyph = np.array([[c == "#" for c in row] for row in BADGE_LETTERS[ch].split("|")])
            word = np.hstack([word, np.zeros((5, 1), bool), glyph])
        left = 1 if word.shape[1] > 28 else 17 - word.shape[1] // 2
        bar = old[:, left:left + word.shape[1] + 1]
        bar[:] = 6
        bar[1:6, :-1][word] = 5
        parts.put(icon, art)


def small_logo(parts, files):
    """The pale logo in the corner of the menu boards, in two sprites."""
    from picture import nearest, rgb
    from textures import ENGLISH_LOGO, pale_logo
    if not ENGLISH_LOGO:
        return
    colors = rgb(Nclr(files["gui_cell01a.nclr"]).colors)[1:16]
    img, alpha = pale_logo(files, (80, 32))
    at, _ = nearest(img.reshape(-1, 3), colors)
    art = np.where(alpha > 0.4, at.reshape(32, 80) + 1, 0).astype(np.uint8)
    left, right = sorted(parts.cells[2], key=lambda s: s.x)
    parts.put(left, art[:, :64])
    parts.put(right, art[:, 64:])


def book(menus):
    """The title on the cover of the album in the main menu: it runs downhill."""
    cover = next(s for s in menus.cells[12] if s.tile == 23)
    art = menus.art(cover)
    for x in range(1, 21):
        y = round(1 + 0.24 * x)
        column = art[y:y + 9, x]
        column[np.isin(column, (2, 3, 4))] = 5
    glyphs = dict(load_font(TINY))
    glyphs["M"] = (0, np.array([[1, 0, 1], [1, 1, 1], [1, 1, 1], [1, 0, 1], [1, 0, 1]], bool))
    mask = letters("ALBUM", font=glyphs)[:5]
    for x in range(mask.shape[1]):
        y = round(3.4 + 0.24 * (x // 4 * 4 + 2))  # a step between two letters, never inside one
        art[y:y + 5, x + 1][mask[:, x]] = 2
    menus.put(cover, art)


def case_keys(panel):
    """大 and 小 on the letter pages of the name keyboard, two keys in one sprite of 16x32: A and a. The kana pages have
    another sprite in its place."""
    keys = next(s for s in panel.cells[2] if s.tile == 115)
    if any(s.tile == keys.tile for c in (0, 1) for s in panel.cells[c]):
        raise ValueError("the keyboard's case keys are not as expected")
    art = panel.art(keys)
    for top, text in ((0, "A"), (16, "a")):
        key = art[top:top + 15, :15]  # inside the dark edge at the right and the bottom
        key[key == 5] = 7
        mask = letters(text, bold=True)
        mask = mask[mask.any(axis=1)]
        y, x = (15 - mask.shape[0]) // 2, (15 - mask.shape[1]) // 2
        key[y:y + mask.shape[0], x:x + mask.shape[1]][mask] = 5
    panel.put(keys, art)


def options(panel):
    """The names under the boxes of the profile and option pages; the day comes after the month, so only a stroke parts
    them."""
    def name(cell, tiles, text):
        old = [s for s in panel.cells[cell] if s.tile in tiles and (s.y > -10 or text == "/")]
        ink = np.bincount(np.concatenate([a[a > 0] for a in (panel.art(s) for s in old)])).argmax()
        art = plate(letters(text), ink, top=2)
        lift = 4 if text == "/" else 2  # on the line of the numbers beside it; else clear of the field's lower edge
        on = np.concatenate([s.x + np.nonzero(panel.art(s))[1] for s in old])  # not all old names fill their sprites
        mid = middle(old) if text == "/" else (on.min() + on.max() + 1) // 2
        panel.swap(cell, old, [(int(mid) - art.shape[1] // 2, old[0].y - lift, art)])
    name(4, (189,), "/")
    panel.cells[4] = [s for s in panel.cells[4] if not (s.tile == 188 and s.art is None and s.y < -10)]
    name(4, (190, 188), "Birthday")  # the bank has no tile left for "(M/D)"; the board above says it
    name(4, (192,), "Gender")
    name(5, (194, 196), "Audio")
    name(5, (197, 199), "Drama screen")


def labels(files):
    banks = {n: Bank(files, "gui_cell_" + n) for n in ("parts01", "mainmenu01", "drama01", "panel01")}
    draw = {"done": done, "tag": tag, "value": value, "button": button, "menu": menu, "drama": drama}
    where = {"menu": "mainmenu01", "drama": "drama01"}
    for kind, cell, text in rows():
        draw[kind](banks[where.get(kind, "parts01")], cell, text)
    parts = banks["parts01"]
    for cell, tile, text in ((5, 52, "Mood"), (5, 49, "Hunger"), (5, 46, "Keeper"), (7, 89, "Name"), (7, 87, "Gender"),
                             (7, 84, "Birthday"), (7, 82, "Title"), (7, 79, "Hand")):
        field(parts, cell, tile, text)
    header(parts)
    sold_out(parts)
    yen(parts)
    badges(parts)
    small_logo(parts, files)
    book(banks["mainmenu01"])
    case_keys(banks["panel01"])
    options(banks["panel01"])
    out = {}
    for b in banks.values():
        out.update(b.save())
    return out


# --- build hook ------------------------------------------------------------------------------------------------------
def redrawn(files):
    out = labels(files)
    for name in PAINTERS:
        new = importlib.import_module(name).paint(files)
        if set(new) & set(out):
            raise ValueError(f"{name} redraws a file another module has: {sorted(set(new) & set(out))}")
        out.update(new)
    return out


def editor(files):
    new = redrawn(files)

    def edit(name, part):
        got = new.get(Path(name).name.lower())
        if got is not None:
            part.__dict__.update(got.__dict__)
    return edit


def main():
    import gfx
    out, want = Path(sys.argv[1]), (sys.argv[2:] or [""])[0]
    out.mkdir(parents=True, exist_ok=True)
    files = {p.name.lower(): p.read_bytes() for p in gfx.DATA.iterdir()}
    for name, part in redrawn(files).items():
        stem, ext = name.rsplit(".", 1)
        if ext != "ncer" or want not in stem:
            continue
        pal = gfx.palette(Nclr(files["gui_cell01a.nclr"]).colors)
        for label, src in (("jp", files), ("en", {**files, **{k: v.save() for k, v in redrawn(files).items()}})):
            cells, mapping = gfx.cells(src[name])
            ch = Ncgr(src[stem + ".ncgr"])
            gfx.contact([(str(i), gfx.draw_cell(ch, pal, c, mapping)) for i, c in enumerate(cells) if c],
                        out / f"{stem}-{label}.png")
        print(stem)
    return 0


if __name__ == "__main__":
    sys.exit(main())
