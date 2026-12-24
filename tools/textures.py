"""textures.py: the texts inside texture packs (.ftx) in English: title logo, maker's name, photo mode, props.

  python -X utf8 tools/textures.py OUTDIR [NAME]     before and after, one above the other

The game cuts these pictures into rectangles (tools/mbs.py lists them): every new text stays inside the one of the
Japanese text it replaces. A painter of redraw.py."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import picture as P

CHUNKY = "LilitaOne-Regular.ttf"

# --- the logo: "Kumatan" and "chi" in the paw -------------------------------------------------------------------------
# D5 in docs/decisions.md: the Japanese logo stays, as there is no official English one. True puts this one everywhere:
# title, corner of the menu boards, photo mode.
ENGLISH_LOGO = False
SIZE = (219, 92)
S = P.SCALE
# letter, left, right, top of a letter without a stem or tail, base line, lean in degrees
WORD = [("K", 9, 32, 14, 68, 4), ("u", 32, 47, 31, 63, -3), ("m", 47, 68, 28, 60, 3), ("a", 68, 84, 29, 61, -3),
        ("t", 83, 98, 17, 60, 3), ("a", 98, 116, 27, 59, -2), ("n", 117, 140, 25, 57, 3)]
CHI = [("c", 156, 166, 47, 70, 0), ("h", 166, 178, 37, 70, 0), ("i", 178, 184, 37, 70, 0)]
# the white shapes that fly in before the logo: (letters, corner of the rectangle, where it lies in the logo, w, h)
THIN = [("Ku", (0, 161), (6, 9), 42, 76), ("ma", (123, 148), (41, 18), 43, 59), ("ta", (179, 145), (69, 15), 48, 49),
        ("n", (123, 207), (108, 12), 44, 47)]
FAT = [("Ku", (74, 92), (3, 5), 49, 84), ("ma", (74, 176), (39, 15), 48, 65), ("ta", (123, 92), (65, 12), 56, 56),
       ("n", (179, 92), (105, 9), 51, 53)]
PAW, PAW_AT = (0, 92, 74, 161), (142, 12)
RIM, BAND = 5.0, 3.2  # width of the outline and of the coloured band inside it


def letter(ch, x0, x1, top, base, lean):
    """The mask of one letter at S times the logo's size, stretched to its place."""
    f = ImageFont.truetype(f"{P.FONTS}/{CHUNKY}", 60 * S)
    a, b, c, d = f.getbbox(ch, anchor="ls")
    m = Image.new("L", (c - a, d - b))
    ImageDraw.Draw(m).text((-a, -b), ch, font=f, fill=255, anchor="ls")
    m = m.resize(((x1 - x0) * S, (base - top) * S), Image.LANCZOS)
    out = Image.new("L", (SIZE[0] * S, SIZE[1] * S))
    out.paste(m, (x0 * S, top * S))
    return out.rotate(lean, resample=Image.BICUBIC, center=((x0 + x1) / 2 * S, base * S))


def join(masks):
    return Image.fromarray(np.max([np.asarray(m) for m in masks], axis=0))


def shapes(px):
    """The masks of the whole logo; px: the original texture's pixel numbers, for the paw."""
    word = [letter(*one) for one in WORD]
    x0, y0, x1, y1 = PAW
    paw = Image.fromarray(((px[y0:y1, x0:x1] > 0) * 255).astype(np.uint8))
    big = Image.new("L", (SIZE[0] * S, SIZE[1] * S))
    # smooth the enlarged steps away
    big.paste(paw.resize((paw.width * S, paw.height * S), Image.BICUBIC), (PAW_AT[0] * S, PAW_AT[1] * S))
    return word, big, join([letter(*one) for one in CHI])


def small(mask, size):
    return np.asarray(mask.resize(size, Image.BOX), float) / 255


def logo(px, size=SIZE, dark=(132, 24, 0), left=(255, 181, 16), right=(255, 90, 0), paw_color=(255, 90, 0),
         white=(255, 255, 255), rim=RIM, band=BAND, shadow=1.5):
    """(picture, cover) of the logo at any size."""
    word, paw, chi = shapes(px)
    text = join(word)
    k = size[0] / SIZE[0]
    img = np.empty((size[1], size[0], 3))
    img[:] = white
    dark_rim = join([P.fat(text, rim * S), P.fat(paw, 2.2 * S)])
    alpha = small(dark_rim, size)
    P.paint(img, np.clip(alpha * 1.6, 0, 1), dark)
    P.paint(img, small(paw, size), paw_color)
    mix = np.clip((np.arange(size[0]) / k - 30) / 90, 0, 1)[None, :, None]
    color = np.array(left, float) * (1 - mix) + np.array(right, float) * mix
    # the band's own dark edge keeps the word apart from the paw
    P.paint(img, small(P.fat(text, rim * S), size), dark)
    over = small(P.fat(text, band * S), size)[..., None]
    img[:] = img * (1 - over) + color * over

    def drop(mask):
        out = Image.new("L", mask.size)
        out.paste(mask, (int(shadow * S), int(shadow * S)))
        return out
    if shadow:
        P.paint(img, small(drop(text), size), dark)
        P.paint(img, small(drop(chi), size) * (small(paw, size) > 0.5), dark)
    P.paint(img, small(text, size), white)
    P.paint(img, small(chi, size), white)
    return img, alpha


def pale_logo(files, size):
    """The logo in the cream and orange of the menus."""
    px = P.Texture(P.ftx(files, "title01_mone.ftx")).px
    return logo(px, size, dark=(247, 173, 123), left=(255, 214, 156), right=(255, 206, 140),
                paw_color=(247, 173, 123), white=(255, 247, 239), shadow=0)


def title(files, out):
    if not ENGLISH_LOGO:
        return
    pack =P.ftx(files, "title01_mone.ftx")
    t = P.Texture(pack)
    px = t.px.copy()
    img, alpha = logo(px)
    box = np.s_[0:SIZE[1], 0:SIZE[0]]
    t.img[box], t.alpha[box] = img, alpha > 0.3
    word, _, chi = shapes(px)
    masks = dict(zip(range(len(word)), word))
    spans = {"Ku": (0, 1), "ma": (2, 3), "ta": (4, 5), "n": (6,)}

    def white(mask, corner, at, w, h):
        cover = small(mask, SIZE)
        piece = np.zeros((h, w))
        cut = cover[at[1]:at[1] + h, at[0]:at[0] + w]
        piece[:cut.shape[0], :cut.shape[1]] = cut
        lost = cover.sum() - cut.sum()
        if lost > 12:
            raise ValueError(f"the logo's letters leave their rectangle at {corner}: {lost:.0f} pixels")
        area = np.s_[corner[1]:corner[1] + h, corner[0]:corner[0] + w]
        t.img[area], t.alpha[area] = 255.0, piece > 0.5
    for text, *place in THIN:
        white(join([masks[i] for i in spans[text]]), *place)
    for text, *place in FAT:
        white(P.fat(join([masks[i] for i in spans[text]]), BAND * S), *place)
    white(chi, (219, 0), (154, 34), 33, 41)
    t.save()
    out["title01_mone.ftx"] = pack


# --- the maker's name ------------------------------------------------------------------------------------------------
def written(shape, text, font, size, box, edge, wide=1.0):
    """(cover, cover with an edge) of a text that fills the width of box (x0, y0, x1, y1), standing on its floor."""
    f = ImageFont.truetype(f"{P.FONTS}/{font}", size * S)
    a, b, c, d = f.getbbox(text, anchor="ls")
    m = Image.new("L", (c - a, d - b))
    ImageDraw.Draw(m).text((-a, -b), text, font=f, fill=255, anchor="ls")
    x0, y0, x1, y1 = box
    k = min((x1 - x0) * S / m.width, (y1 - y0) * S / m.height * wide)
    m = m.resize((int(m.width * k), int(min(m.height * k / 1.0, (y1 - y0) * S))), Image.LANCZOS)
    big = Image.new("L", (shape[1] * S, shape[0] * S))
    big.paste(m, (int((x0 + x1) * S / 2 - m.width / 2), int(y1 * S - m.height)))
    return small(big, shape[::-1]), small(P.fat(big, edge * S), shape[::-1])


TOOT = (".#...........#.",
        "###..#...#..###",
        ".#..#.#.#.#..#.",
        ".#..#.#.#.#..#.",
        ".##..#...#...##")


def bitmap(rows):
    return np.array([[ch == "#" for ch in row] for row in rows])


def maker(files, out):
    pack = P.ftx(files, "logo01_mone.ftx")
    t = P.Texture(pack, 1)
    shape = t.px.shape
    for text, area in (("Ashinaga", (133, 74, 214, 94)), ("Ojisan", (98, 215, 184, 234))):
        x0, y0, x1, y1 = area
        t.alpha[y0:y1, x0:x1] = False
        if text == "Ojisan":  # the old letters reach into the white edge of the line under them
            t.img[y1, x0:x1], t.alpha[y1, x0:x1] = 255.0, True
        core, edge = written(shape, text, CHUNKY, 30, (x0 + 2, y0 + 1, x1 - 2, y1 - 1), 1.0, wide=1.25)
        on = edge > 0.35
        new = np.full(shape + (3,), 255.0)
        P.paint(new, core, (16, 16, 16))
        t.img[on], t.alpha[on] = new[on], True
    t.alpha[64:72, 130:153] = False                     # ぴー, the sound of his pipe
    ys, xs = np.nonzero(bitmap(TOOT))
    t.img[65 + ys, 135 + xs], t.alpha[65 + ys, 135 + xs] = (74, 74, 74), True
    t.save()
    out["logo01_mone.ftx"] = pack


# --- touch and photo mode --------------------------------------------------------------------------------------------
# English, rectangle, side it leans on ("l" "r" "c"), distance from that side, row of the capitals' tops
PHOTO = [("Keep", (146, 0, 186, 15), "c", 0, 2), ("Move", (186, 0, 216, 14), "l", 1, 2),
         ("Fram", (146, 15, 187, 26), "r", 0, 0), ("ing", (107, 74, 148, 87), "l", 0, -2),
         ("left", (205, 15, 216, 27), "l", 0, 1), ("Pat", (139, 29, 184, 42), "r", 2, 1),
         ("Exit", (184, 29, 214, 43), "r", 2, 2), ("Flick", (172, 64, 216, 76), "l", 2, 1),
         ("Shoot", (172, 76, 201, 90), "l", 2, 2), ("Chance", (129, 92, 166, 105), "l", 1, 1),
         ("Film", (167, 105, 186, 117), "l", 0, 1), ("Shutter", (0, 107, 48, 120), "r", 2, 4),
         ("button to", (103, 117, 145, 128), "r", 0, 0), ("keep", (139, 42, 174, 53), "l", 3, 0)]
LEFT = (".#......#..",  # the usual letters are 14 wide, the sprite of 枚 is 11 and starts close behind the number
        ".#.....#.#.",
        ".#.....#.#.",
        ".#..#..####",
        ".#.#.#.#.#.",
        ".#.###.#.#.",
        ".#.#...#.#.",
        ".#.#...#.#.",
        ".#..##.#..#")
LOGO_LEFT, LOGO_RIGHT = (0, 0, 41, 34), (77, 0, 120, 29)


def photo(files, out):
    from redraw import letters
    pack = P.ftx(files, "gui_01.ftx")
    t = P.Texture(pack)
    for text, (x0, y0, x1, y1), side, off, top in PHOTO:
        area = t.px[y0:y1, x0:x1]
        ink = t.pal[1] if (area == 1).any() else t.pal[10]  # dark on the light board; pale in the bars, which are colour 3
        t.alpha[y0:y1, x0:x1] = False
        if not text:
            continue
        m = bitmap(LEFT) if text == "left" else letters(text, bold=False)
        m = m[max(0, -top):][: y1 - y0 - max(0, top)]
        w = m.shape[1]
        if w + off > x1 - x0:
            raise ValueError(f"photo label {text!r}: {w} pixels, room for {x1 - x0 - off}")
        x = {"l": x0 + off, "r": x1 - w - off, "c": (x0 + x1 - w) // 2}[side]
        ys, xs = np.nonzero(m)
        t.img[y0 + max(0, top) + ys, x + xs], t.alpha[y0 + max(0, top) + ys, x + xs] = ink, True
    if ENGLISH_LOGO:
        img, alpha = pale_logo(files, (LOGO_LEFT[2] + LOGO_RIGHT[2] - LOGO_RIGHT[0], 35))
        for (x0, y0, x1, y1), at in ((LOGO_LEFT, 0), (LOGO_RIGHT, LOGO_LEFT[2])):
            h = y1 - y0
            t.img[y0:y1, x0:x1], t.alpha[y0:y1, x0:x1] = img[:h, at:at + x1 - x0], alpha[:h, at:at + x1 - x0] > 0.4
    t.save()
    out["gui_01.ftx"] = pack


# --- props -----------------------------------------------------------------------------------------------------------
def bear(files, out):
    """The stuffed bear as it stands there, and once more in the pictures of Kumatan playing with it."""
    for name, index in (("ath05.ftx", 0), ("k_ath03.ftx", 4)):
        pack = P.ftx(files, name)
        t = P.Texture(pack, index)
        yellow, ink = np.array((255, 231, 41)), t.img[42, 124].copy()  # the ground, the black of the bear on it
        area = np.zeros(t.px.shape, bool)
        for x in range(107, 143):  # the three characters, on a sign that leans to the left
            y = round(15 - (x - 107) * 0.13)
            area[y - 1:y + 12, x] = True
        t.img[area] = yellow
        P.along(t.img, [(110.5, 21), (124, 19.2), (138.5, 17.4)], "BEARS!", CHUNKY, 13.5, [ink], clip=area, sharp=0.4)
        t.save()
        out[name] = pack


def plaque(t, x0, y0, x1, y1):
    """The toilet's hanging board, "WC" one letter above the other."""
    from redraw import letters
    board = np.s_[y0:y1, x0:x1]
    px = t.px[board]
    ground = np.bincount(px[px > 0], minlength=16).argmax()
    ink = t.pal[7]
    t.img[board] = t.pal[ground]
    y = y0 + (y1 - y0 - 21) // 2
    for ch in "WC":
        m = letters(ch, bold=True)[:9]
        m = m[:, m.any(axis=0)]
        x = x0 + (x1 - x0 - m.shape[1]) // 2
        ys, xs = np.nonzero(m)
        t.img[y + ys, x + xs] = ink
        y += 12


def toilet(files, out):
    for name, index, area in (("obj_010b.ftx", 0, (29, 27, 39, 55)), ("k_obj_010a.ftx", 2, (29, 27, 39, 55))):
        pack = P.ftx(files, name)
        t = P.Texture(pack, index)
        plaque(t, *area)
        t.save()
        out[name] = pack


def oranges(files, out):
    pack = P.ftx(files, "obj_140e.ftx")
    t = P.Texture(pack)
    red = t.pal[3].copy()
    hole = P.spread(t.px == 3)
    P.heal(t.img, hole, across=3.0, known=t.alpha & (t.px != 2) & (t.px != 7) & (t.px != 10))
    P.along(t.img, [(63, 41), (41, 41), (19, 41)], "ORANGES", CHUNKY, 12, [red], sharp=0.4)  # the box is upside down
    t.save()
    out["obj_140e.ftx"] = pack


def tv(files, out):
    from redraw import letters
    pack = P.ftx(files, "k_obj_080a.ftx")
    t = P.Texture(pack, 8)
    for (x0, y0, x1, y1), text in (((159, 0, 189, 11), "Living..."), ((121, 57, 157, 67), "Life...")):
        ink = t.pal[t.px[y0:y1, x0:x1][t.px[y0:y1, x0:x1] > 0].min()].copy()
        t.alpha[y0:y1, x0:x1] = False
        m = letters(text)[: y1 - y0]
        ys, xs = np.nonzero(m)
        x = x0 + (x1 - x0 - m.shape[1]) // 2
        t.img[y0 + ys, x + xs], t.alpha[y0 + ys, x + xs] = ink, True
    t.save()
    out["k_obj_080a.ftx"] = pack


ALL = {"title": title, "maker": maker, "photo": photo, "bear": bear, "toilet": toilet, "oranges": oranges, "tv": tv}


def paint(files, only=None):
    out = {}
    for name, do in ALL.items():
        if not only or name == only:
            do(files, out)
    return out


def main():
    import gfx
    import mbs
    from nitro import Ftx
    folder, only = Path(sys.argv[1]), (sys.argv[2:] or [None])[0]
    folder.mkdir(parents=True, exist_ok=True)
    files = {p.name.lower(): p.read_bytes() for p in gfx.DATA.glob("*.ftx")}
    for name, part in paint(files, only).items():
        for i, (old, new) in enumerate(zip(mbs.sheets(Ftx(files[name])), mbs.sheets(Ftx(part.save())))):
            if old.tobytes() == new.tobytes():
                continue
            both = Image.new("RGB", (old.width, old.height * 2 + 4), (90, 110, 150))
            both.paste(old, (0, 0), old)
            both.paste(new, (0, old.height + 4), new)
            both.save(folder / f"{name[:-4]}_{i}.png")
            print(f"{name} texture {i}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
