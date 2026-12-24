"""signs.py: the signs in the scenery, title, map and gallery pictures, in English (a painter of redraw.py).

Each sign is wiped (the old letters are found by colour and filled with the wood or paper around them) and lettered
again at the same place and in the same colours. The four times of day share the drawing, so one description serves all.

  python -X utf8 tools/signs.py OUTDIR [NAME]    before and after, enlarged, for every sign"""
import sys
from pathlib import Path

import numpy as np

import picture as P
import redraw
from redraw import letters, load_font
from textures import written

TINY = load_font(redraw.TINY)

ZOO = "NIGIWAI ZOO"
CHUNKY, BRUSH = "LilitaOne-Regular.ttf", "PatrickHand-Regular.ttf"


def shut(mask, n):
    """Close gaps of up to 2n pixels in a mask."""
    return ~P.spread(~P.spread(mask, n), n)


def band(shape, points, above, below, x=None):
    """Mask of the pixels within a distance of a curve, optionally between two columns."""
    at = P.curve(points)
    ys, xs = np.mgrid[:shape[0], :shape[1]]
    out = np.zeros(shape, bool)
    for t in np.linspace(-0.12, 1.12, 500):
        cx, cy, ang = at(t)
        # signed distance along the normal, only for the slice of picture this point is responsible for
        c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        u, v = (xs - cx) * c - (ys - cy) * s, (xs - cx) * s + (ys - cy) * c
        out |= (abs(u) < 1.2) & (v > -above) & (v < below)
    if x:
        out &= (xs >= x[0]) & (xs < x[1])
    return out


def lettering(img, bright=120):
    """Mask of the bright toy letters on wood: cream edges, red, green and teal fills, and what the edges enclose."""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    return (b > bright) | (g > r + 8) | (r > g + 95)


def arch(img, guide, points, size, zone, colors, edge, gap=0.0, width=1.0, shade=1, grain=3.0, text=ZOO, close=2,
         old=None, sharp=0.3, bright=120):
    """Wipe and letter one arched board. guide: the picture whose colours show where the old letters are."""
    hole = (lettering(guide, bright) if old is None else old) & zone
    hole = P.spread(shut(hole, close), shade) & zone
    light = img.sum(axis=2)
    shadow = light < 0.86 * np.median(light[zone & ~hole])  # drop shadows and the board's rim: not to be copied
    hole |= shadow & P.spread(hole, 4) & zone
    P.heal(img, hole, across=grain, known=zone & ~shadow, reach=40)
    P.along(img, points, text, CHUNKY, size, colors, edge=edge, width=width, gap=gap, clip=zone, sharp=sharp)


def sample(img, spots, r=1):
    """Median colours around some points."""
    return [np.median(img[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 3), axis=0) for x, y in spots]


def times(files, name):
    """The four times of day of a scene; the first is the guide for the others."""
    pics = [P.Screen(files, name + t) for t in "abcd"]
    return pics, pics[0].img.copy()


def gate(files, out):
    pics, guide = times(files, "nigi_bg01")
    # the screen wraps round: 8 more rows and columns are kept on the far side for when the picture shakes
    turn = (lambda a: np.roll(a, (8, 8), (0, 1))), (lambda a: np.roll(a, (-8, -8), (0, 1)))
    guide = turn[0](guide)[:64, :272]
    points = [(24, 32), (134, 17), (249, 32)]
    zone = band(guide.shape[:2], points, 30, 10.5, (10, 262))  # not lower: there the board has its dark rim
    for p in pics:
        whole = turn[0](p.img)
        img = whole[:64, :272].copy()
        colors, cream = toys(img, guide, zone)
        arch(img, guide, points, 25, zone, colors, cream, gap=3, width=1.6)
        whole[:64, :272] = img
        p.img = turn[1](whole)
        out.update(p.save())


def toys(img, guide, zone):
    """[red, teal, green, orange] of the old letters and the cream of their edges, wherever they are in the zone."""
    r, g, b = guide[..., 0], guide[..., 1], guide[..., 2]
    red = zone & (r > 200) & (g < 150) & (b < 125) & (r - g > 95)
    teal = zone & (b > g - 40) & (g > r + 25) & (b > 120)
    green = zone & (g > r + 25) & (b < g - 60)
    cream = zone & (r > 215) & (g > 200) & (b > 140)
    if red.sum() <= 6:  # the small map has a paler red
        red = zone & (r > 200) & (g < 140) & (b > 80) & (r - g > 70)
    c = [P.typical(img, m) if m.sum() > 6 else None for m in (red, teal, green)]
    if any(x is None for x in c):
        raise ValueError(f"old letters not found: {[int(m.sum()) for m in (red, teal, green)]}")
    return [c[0], c[1], c[2], (c[0] * 0.55 + np.array((255, 190, 50)) * c[0].max() / 255 * 0.45)], P.typical(img, cream)


def title(files, out):
    """The title's background, and the same picture as sprites on the bottom screen."""
    points = [(65, 79), (111, 36), (171, 14)]
    screen = P.Screen(files, "title_bg01")
    guide = screen.img.copy()
    zone = band(guide.shape[:2], points, 12, 12) & ~(guide[..., 2] > 225)
    cell = P.Cell(files, "gui_cell_title01", 0, "gui_cell_title01.nclr")
    for p in (screen, cell):
        colors, cream = toys(p.img, guide, zone)
        arch(p.img, guide, points, 16, zone, colors, cream, gap=2, width=1.2, grain=1.0, close=1)
        out.update(p.save())
    # "Touch the screen!", three sprites of their own over the picture
    line = P.Cell(files, "gui_cell_title01", 1, "gui_cell_title01.nclr", lambda w, h, sub: (w, h) == (64, 32), cell.ncgr)
    colors = line.pal[8 * 16:9 * 16]
    core, edge = written(line.alpha.shape, "Touch the screen!", CHUNKY, 30, (4, 4, 188, 27), 2.0)
    line.alpha[:] = edge > 0.4
    line.img[:] = colors[14]
    P.paint(line.img, core, colors[2])
    out.update(line.save())


def plan(files, out):
    """The zoo map."""
    cell = P.Cell(files, "gui_cell_map01", 0, "gui_cell01a.nclr", want=lambda w, h, sub: w == 64)
    points = [(87, 17.5), (128, 9.5), (168, 17)]
    guide = cell.img.copy()
    zone = band(guide.shape[:2], points, 5.5, 6.5)
    colors, cream = toys(cell.img, guide, zone)
    r, g, b = guide[..., 0], guide[..., 1], guide[..., 2]
    old = lettering(guide, 100) | (r - g > 70) & (b > 80)
    arch(cell.img, guide, points, 11, zone, colors, cream, gap=1, width=0.9, close=1, shade=0, old=old)
    out.update(cell.save())
    for tile in (18, 19):  # two small sprites over the board that hold the red letters
        cell.px[tile * 256:(tile + 1) * 256] = 0
    cell.ncgr.set_pixels(cell.px.tobytes())


def party(files, out):
    """Gallery picture 7, large and small."""
    for name, screens, rows, k in (("gallery_07_s", None, None, 1), ("gallery_07", [f"gallery_07{c}" for c in "abc"],
                                                                 STRIPS, 2)):
        p = P.Screen(files, name, screens, rows)
        points = [(66 * k, 22 * k), (126 * k, 7 * k), (194 * k, 26 * k)]
        guide = p.img.copy()
        zone = band(guide.shape[:2], points, 13 * k, 9 * k, (56 * k, 203 * k))
        # the board's rim is all dark; anything lighter than its shadow line belongs to the board
        zone &= ~shape_of(zone.shape, [(150 * k, 21 * k), (170 * k, 27 * k), (205 * k, 43 * k), (205 * k, 60 * k),
                                       (150 * k, 60 * k)])
        r, g, b = guide[..., 0], guide[..., 1], guide[..., 2]
        leaves = (g > r + 40) & (b < g - 40) & (r < 90)
        leaves[:, :150 * k] = False
        zone &= ~P.spread(leaves, 2)
        colors, cream = toys(p.img, guide, zone)
        arch(p.img, guide, points, 15 * k, zone, colors, cream, gap=2 * k, width=1.1 * k, close=k, shade=k)
        out.update(p.save())


def print_on(img, text, x, y, color, font=None, clip=None):
    """Pixel letters with their top left corner at x, y."""
    mask = letters(text, font or TINY)
    h, w = mask.shape
    spot = np.zeros(img.shape[:2], bool)
    spot[y:y + h, x:x + w] = mask[:, :max(0, img.shape[1] - x)]
    if clip is not None:
        spot &= clip
    img[spot] = color


def rect(shape, x0, y0, x1, y1):
    out = np.zeros(shape[:2], bool)
    out[y0:y1, x0:x1] = True
    return out


def ink(img, zone, part=0.88, other=False):
    """Mask of what is darker (or, with other, brighter) than the ground of a zone, and that colour's median."""
    light = img.sum(axis=2)
    ground = np.percentile(light[zone], 25 if other else 70)
    mask = zone & (light > ground / part if other else light < ground * part)
    return mask, P.typical(img, mask)


def stall(files, out):
    """The shop stall behind Rabitan's house: its board runs on behind the pillar."""
    pics, guide = times(files, "rabi_bg01")
    zone = rect(guide.shape, 33, 82, 83, 90)
    old, _ = ink(guide, zone, 0.93)
    for p in pics:
        color = P.typical(p.img, ink(guide, zone, 0.85)[0])
        P.heal(p.img, P.spread(old, 1) & zone, known=zone)
        print_on(p.img, "NIGIWAI ZOO", 36, 84, color, clip=zone)
        out.update(p.save())


def old_zoo(files, out):
    """The gate of the Onboro Zoo with its painted name, the notice and the opening hours."""
    pics, guide = times(files, "boro_bg01")
    name, note = rect(guide.shape, 46, 46, 210, 82), rect(guide.shape, 177, 86, 207, 100)
    hours = rect(guide.shape, 99, 101, 117, 106)
    pale = guide[..., 2] > 150
    # the sky between the round tops of the planks and under them is pale too: it is no letter and no wood
    cream = rect(guide.shape, 48, 50, 207, 77) & pale & (guide[..., 0] > 225) & (guide[..., 2] < 225)
    wood = name & ~(pale & ~cream)
    red = note & (guide[..., 0] - guide[..., 2] > 40)
    grey, _ = ink(guide, hours, 0.93)
    for p in pics:
        img = p.img
        color, alarm, pen = P.typical(img, cream), P.typical(img, note & (guide[..., 0] - guide[..., 2] > 140)), None
        pen = P.typical(img, grey) * 0.8
        P.heal(img, P.spread(cream, 2) & wood, across=0.3, known=wood)
        P.along(img, [(56, 66), (127, 61), (199, 67)], "Onboro Zoo", BRUSH, 31, [color], edge=color, width=0.7, gap=1,
                clip=wood, sharp=0.5)
        P.heal(img, P.spread(red, 1) & note, known=note)
        print_on(img, "NOTICE", 180, 87, alarm)
        print_on(img, "REPAIRS", 180, 94, alarm)
        P.heal(img, P.spread(grey, 1) & hours, known=hours)
        print_on(img, "OPEN", 100, 101, pen)
        out.update(p.save())


def mountain(files, out):
    """Monkey Mountain: letters carved into the rock at the left edge."""
    pics, guide = times(files, "saru_bg01")
    guide = np.roll(guide, (8, 8), (0, 1))[:72, :80]
    ys, xs = np.mgrid[:72, :80]
    zone = (ys - xs * 0.95 < 26) & (xs < 48) & (ys < 56) & (ys + xs * 1.0 < 98) & (xs * 0.62 - ys < 22)
    zone &= guide[..., 0] > 190
    old, _ = ink(guide, zone, 0.95)
    for p in pics:
        whole = np.roll(p.img, (8, 8), (0, 1))
        img = whole[:72, :80].copy()
        color = P.typical(img, ink(guide, zone, 0.86)[0])
        ground = np.median(img[zone & ~P.spread(old, 1)], axis=0)
        P.heal(img, P.spread(old, 1) & zone, across=1, known=zone)
        P.paint(img, zone * 0.35, ground)
        # upright and in steps, as the old ones; turned letters run together, "Mountain" as well has no room
        x = 11
        for k, ch in enumerate("MONKEYS"):
            print_on(img, ch, x, 9 + 4 * k, color, redraw.GLYPHS)
            x += letters(ch).shape[1] + 1
        whole[:72, :80] = img
        p.img = np.roll(whole, (-8, -8), (0, 1))
        out.update(p.save())


def junk(files, out):
    """Sarujii's room: beer poster, jar and box of mandarins."""
    p = P.Screen(files, "saru_bg02")
    img = p.img
    beer, jar, box = rect(img.shape, 42, 65, 55, 84), rect(img.shape, 47, 95, 65, 115), rect(img.shape, 210, 82, 241, 90)
    for zone, part in ((beer, 0.8), (jar, 0.85), (box, 0.85)):
        old, color = ink(img, zone, part)
        P.heal(img, P.spread(old, 1) & zone, across=1, known=zone)
        if zone is beer:
            for k, ch in enumerate("BEE"):
                P.along(img, [(45.5 + k * 1.1, 69 + k * 6.5), (46.5 + k * 1.1, 69 + k * 6.5), (47.5 + k * 1.1, 69 + k * 6.5)],
                        ch + " ", CHUNKY, 9, [color], sharp=0.4)
        elif zone is jar:
            P.along(img, [(50.5, 105), (56, 105), (61.5, 105)], "APE", CHUNKY, 12, [color], clip=zone, sharp=0.4)
        else:
            print_on(img, "ORANGES", 211, 83, color)
    out.update(p.save())


def shape_of(shape, points):
    """Mask of a polygon."""
    from PIL import Image, ImageDraw
    m = Image.new("1", (shape[1], shape[0]))
    ImageDraw.Draw(m).polygon([tuple(p) for p in points], fill=1)
    return np.asarray(m).copy()


def board(files, out):
    """Gallery picture 14, large and small: the start of the zoo's name on a tilted board, partly behind Rabitan."""
    left = [(0, 72), (22, 60), (80, 90), (90, 100), (88, 107), (82, 114), (79, 128), (72, 131), (59, 132), (62, 143),
            (50, 138), (40, 128), (24, 122), (0, 122)]
    right = [(96, 124), (102, 116), (115, 118), (113, 134), (104, 140), (99, 140), (96, 147)]
    for name, screens, rows, k in (("gallery_14_s", None, None, 0.5),
                                   ("gallery_14", [f"gallery_14{c}" for c in "abc"], STRIPS, 1)):
        p = P.Screen(files, name, screens, rows)
        zone = np.zeros(p.img.shape[:2], bool)
        for poly in (left, right):
            zone |= shape_of(zone.shape, [(x * k, y * k) for x, y in poly])
        guide = p.img.copy()
        colors, cream = toys(p.img, guide, zone)
        points = [(x * k, y * k) for x, y in ((21, 96), (62, 116), (104, 137))]
        arch(p.img, guide, points, 46 * k, zone, colors, cream, width=2.2 * k, shade=1, grain=1, text="NIG", bright=130)
        out.update(p.save())


def badge(files, out):
    """Gallery picture 5: Sumomo's name badge, half behind the cat. In the small copy it is an unreadable smudge."""
    p = P.Screen(files, "gallery_05", [f"gallery_05{c}" for c in "abc"], STRIPS)
    zone = rect(p.img.shape, 354, 305, 373, 316)
    old = zone & (p.img[..., 0] - p.img[..., 2] > 20)
    color = P.typical(p.img, old)
    p.img[P.spread(old, 1) & zone] = np.percentile(p.img[zone], 90, axis=0)
    print_on(p.img, "SUMOMO", 355, 308, color, clip=zone)
    out.update(p.save())


STRIPS = [(64, 192), (192, 320), (320, 448)]  # rows of the three screens that make up a big gallery picture
SIGNS = {"gate": gate, "title": title, "plan": plan, "party": party, "stall": stall, "old_zoo": old_zoo,
         "mountain": mountain, "junk": junk, "board": board, "badge": badge}


def paint(files):
    P.FONTS = str(Path(__file__).resolve().parents[1] / "fonts")
    out = {}
    for fn in SIGNS.values():
        fn(files, out)
    return out


def main():
    from PIL import Image

    import gfx
    from nitro import Ncgr, Nclr, Nscr
    folder, want = Path(sys.argv[1]), sys.argv[2:]
    folder.mkdir(parents=True, exist_ok=True)
    P.FONTS = str(Path(__file__).resolve().parents[1] / "fonts")
    files = {p.name.lower(): p.read_bytes() for p in gfx.DATA.iterdir()}
    for name, fn in SIGNS.items():
        if want and name not in want:
            continue
        new = {}
        fn(files, new)
        after = {**files, **{k: v.save() for k, v in new.items()}}
        for k in sorted(new):
            stem, ext = k.rsplit(".", 1)
            if ext != "ncgr":
                continue
            screens = [f for f in files if f.endswith(".nscr") and f.startswith(stem)]
            pair = []
            for src in (files, after):
                if stem + "a.nscr" in files and stem + ".nscr" not in files:
                    pair.append(P.Screen(src, stem, [stem + c for c in "abc"], STRIPS).img.astype(np.uint8))
                elif screens:
                    pal = gfx.palette(Nclr(src[stem + ".nclr"]).colors)
                    pair.append(np.asarray(gfx.draw_bg(Ncgr(src[k]), pal, src[screens[0]])))
                else:
                    own = stem + ".nclr" if stem + ".nclr" in src else "gui_cell01a.nclr"
                    cells, mode = gfx.cells(src[stem + ".ncer"])
                    pair.append(np.asarray(gfx.draw_cell(Ncgr(src[k]), gfx.palette(Nclr(src[own]).colors), cells[0], mode)))
            a, b = pair
            ys, xs = np.nonzero((a != b).any(axis=2))
            box = np.s_[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
            both = np.concatenate((a[box], b[box]))
            zoom = max(1, min(6, 1200 // both.shape[1]))
            Image.fromarray(both).resize((both.shape[1] * zoom, both.shape[0] * zoom), 0).save(folder / f"{stem}.png")
            print(name, stem, f"{(a != b).any(axis=2).sum()} pixels changed", xs.min(), ys.min(), xs.max(), ys.max())
    return 0


if __name__ == "__main__":
    sys.exit(main())
