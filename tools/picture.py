"""picture.py: repaint parts of screens, cells and textures as ordinary RGB pictures (used by the painters of redraw.py).

A picture object has .img, a float array (rows, columns, 3) of the original as the game shows it. Change it, then save():
only the tiles whose pixels changed are written again, in the colours the file already has. Palettes never change."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from nitro import Ftx, Ncer, Ncgr, Nclr, Nscr

FONTS = "fonts"


def rgb(colors):
    c = np.array(colors, dtype=int)
    v = np.stack((c & 31, c >> 5 & 31, c >> 10 & 31), axis=1)
    return ((v << 3) | (v >> 2)).astype(float)


def nearest(pixels, pal):
    """Index of the closest colour for each pixel, and the total error. Green counts most, as for the eye."""
    d = ((pixels[:, None, :] - pal[None]) ** 2 * (3, 6, 1)).sum(axis=2)
    at = d.argmin(axis=1)
    return at, d[np.arange(len(at)), at].sum()


class Screen:
    """One or more screens over one tile file. The big gallery pictures are three screens, each with its own 1024 tiles."""

    def __init__(self, files, name, screens=None, view=None):
        self.name, self.screens = name, screens or [name]
        self.ncgr = Ncgr(files[name + ".ncgr"])
        self.px = np.frombuffer(self.ncgr.pixels(), np.uint8).copy().reshape(-1, 64)
        self.pal = rgb(Nclr(files[name + ".nclr"]).colors)
        self.nscr = [Nscr(files[s + ".nscr"]) for s in self.screens]
        w, h = self.nscr[0].w, self.nscr[0].h
        self.w, self.h = w, h
        parts = []
        for k, scr in enumerate(self.nscr):
            img = np.zeros((h, w, 3))
            for x, y, e in self.spots(scr):
                img[y:y + 8, x:x + 8] = self.tile(e, k)
            parts.append(img)
        self.rows = view or [(0, h)]  # the rows of each screen that make up the picture, top to bottom
        self.img = np.concatenate([p[a:b] for p, (a, b) in zip(parts, self.rows)])
        self.was = self.img.copy()

    def spots(self, scr):
        for n, e in enumerate(scr.entries[:self.w * self.h // 64]):
            block = n // 1024
            across = max(1, self.w // 256)
            yield (block % across * 32 + n % 32) * 8, (block // across * 32 + n % 1024 // 32) * 8, e

    def tile(self, e, k):
        t = self.px[k * 1024 + (e & 0x3FF)].reshape(8, 8)
        t = t[::-1] if e & 0x800 else t
        t = t[:, ::-1] if e & 0x400 else t
        return self.pal[(e >> 12) * 16 + t]

    def save(self):
        out, top = {}, 0
        for k, (scr, (a, b)) in enumerate(zip(self.nscr, self.rows)):
            use = {}
            for e in scr.entries:
                use[e & 0x3FF] = use.get(e & 0x3FF, 0) + 1
            spare = [t for t in range(min(1024, len(self.px) - k * 1024)) if t not in use]
            subs = sorted({e >> 12 for e in scr.entries})
            changed = False
            for n, (x, y, e) in enumerate(self.spots(scr)):
                if not a <= y < b:
                    continue
                box = np.s_[y - a + top:y - a + top + 8, x:x + 8]
                if np.array_equal(self.img[box], self.was[box]):
                    continue
                changed = True
                want = self.img[box].reshape(-1, 3)
                size = 16 if self.ncgr.bpp == 4 else 256
                tries = [(*nearest(want, self.pal[s * 16 + 1:s * 16 + size]), s) for s in subs]
                at, _, sub = min(tries, key=lambda t: t[1])
                t = e & 0x3FF
                if use[t] > 1:
                    if not spare:
                        raise ValueError(f"{self.name}: no spare tile for a changed one that is used twice")
                    use[t] -= 1
                    t = spare.pop()
                    use[t] = 1
                self.px[k * 1024 + t] = at + 1
                scr.entries[n] = t | sub << 12
            if changed:
                out[self.screens[k] + ".nscr"] = scr
            top += b - a
        self.ncgr.set_pixels(self.px.tobytes())
        out[self.name + ".ncgr"] = self.ncgr
        return out


class Cell:
    """A picture made of 64x64 sprites in one cell, in one or two layers with a palette each."""

    SIZES = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
             2: [(8, 16), (8, 32), (16, 32), (32, 64)]}

    def __init__(self, files, name, cell, palette, want=lambda w, h, sub: w == 64 and h == 64, part=None):
        self.name = name
        self.ncer = Ncer(files[name + ".ncer"])
        self.ncgr = part or Ncgr(files[name + ".ncgr"])
        self.px = np.frombuffer(self.ncgr.pixels(), np.uint8).copy()
        self.pal = rgb(Nclr(files[palette]).colors)
        self.sprites = []
        for a0, a1, a2 in self.ncer.cells[cell][1]:
            w, h = self.SIZES[a0 >> 14][a1 >> 14]
            x, y = a1 & 0x1FF, a0 & 0xFF
            if want(w, h, a2 >> 12):
                self.sprites.append((x - 512 * (x > 255), y - 256 * (y > 127), w, h, (a2 & 0x3FF) * 256, a2 >> 12))
        self.x0, self.y0 = min(s[0] for s in self.sprites), min(s[1] for s in self.sprites)
        w = max(s[0] + s[2] for s in self.sprites) - self.x0
        h = max(s[1] + s[3] for s in self.sprites) - self.y0
        self.img, self.alpha = np.zeros((h, w, 3)), np.zeros((h, w), bool)
        for s in reversed(self.sprites):
            art, box = self.art(s), self.box(s)
            on = art > 0
            self.img[box][on] = self.pal[s[5] * 16 + art][on]
            self.alpha[box] |= on
        self.was, self.solid = self.img.copy(), self.alpha.copy()

    def box(self, s):
        return np.s_[s[1] - self.y0:s[1] - self.y0 + s[3], s[0] - self.x0:s[0] - self.x0 + s[2]]

    def art(self, s):
        x, y, w, h, at, _ = s
        return self.px[at:at + w * h].reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)

    def save(self):
        """Changed pixels go into the top layer that can show them best; the layers above become clear there."""
        diff = (self.img != self.was).any(axis=2) | (self.alpha != self.solid)
        places = {}
        for s in self.sprites:
            places.setdefault(s[:4], []).append(s)
        for layers in places.values():
            box = self.box(layers[0])
            todo = diff[box]
            if not todo.any():
                continue
            want = self.img[box][todo]
            pals = np.concatenate([self.pal[s[5] * 16 + 1:s[5] * 16 + 16] for s in layers])
            at, _ = nearest(want, pals)
            at = np.where(self.alpha[box][todo], at, -1)
            for k, s in enumerate(layers):
                art = self.art(s).copy()
                # a layer under the chosen one keeps its pixel: it is covered
                art[todo] = np.where(at // 15 == k, at % 15 + 1, np.where((at // 15 > k) | (at < 0), 0, art[todo]))
                w, h = s[2], s[3]
                self.px[s[4]:s[4] + w * h] = art.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1)
        self.ncgr.set_pixels(self.px.tobytes())
        return {self.name + ".ncgr": self.ncgr}


class Texture:
    """One texture of an open Ftx. .alpha: which pixels are drawn at all."""

    def __init__(self, ftx, index=0):
        self.tex = ftx.textures[index]
        self.pal = rgb(self.tex.colors)
        self.px = np.frombuffer(self.tex.pixels(), np.uint8).reshape(self.tex.h, self.tex.w).copy()
        self.img, self.alpha = self.pal[self.px], self.px > 0
        self.was, self.solid = self.img.copy(), self.alpha.copy()

    def save(self):
        diff = (self.img != self.was).any(axis=2) | (self.alpha != self.solid)
        if diff.any():
            at, _ = nearest(self.img[diff], self.pal[1:16])
            self.px[diff] = np.where(self.alpha[diff], at + 1, 0)
            self.tex.set_pixels(self.px.tobytes())


def ftx(files, name):
    return Ftx(files[name])


# --- painting --------------------------------------------------------------------------------------------------------
def heal(img, hole, across=3.0, reach=24, known=None):
    """Fill the hole from its surroundings: each pixel copies the nearest good one, where a step up or down counts
    `across` times as much as a step sideways (wood grain and stone run sideways). known: mask of what may be copied."""
    ys, xs = np.nonzero(hole)
    h, w = hole.shape
    steps = [(dy, dx) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1)]
    steps.sort(key=lambda s: (s[0] * across) ** 2 + s[1] ** 2)
    src, good = img.copy(), ~hole if known is None else known & ~hole
    for dy, dx in steps:
        if not len(ys):
            break
        v, u = ys + dy, xs + dx
        ok = (v >= 0) & (v < h) & (u >= 0) & (u < w)
        ok[ok] = good[v[ok], u[ok]]
        img[ys[ok], xs[ok]] = src[v[ok], u[ok]]
        ys, xs = ys[~ok], xs[~ok]


def spread(mask, n=1):
    """The mask grown by n pixels in all eight directions."""
    if not n:
        return mask.copy()
    m = np.pad(mask, n)
    out = m.copy()
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out[n:-n, n:-n]


def paint(img, cover, color):
    """Blend one colour in, cover 0..1 per pixel."""
    img[:] = img * (1 - cover[..., None]) + np.asarray(color, float) * cover[..., None]


SCALE = 8


def glyphs(font, size, text):
    """[(character, big mask cut to its ink, x offset, y offset, advance)] at SCALE times the size."""
    f = ImageFont.truetype(f"{FONTS}/{font}", int(size * SCALE))
    out = []
    for ch in text:
        x0, y0, x1, y1 = f.getbbox(ch, anchor="ls")
        m = Image.new("L", (max(1, x1 - x0), max(1, y1 - y0)))
        ImageDraw.Draw(m).text((-x0, -y0), ch, font=f, fill=255, anchor="ls")
        out.append((ch, m, x0, y0, f.getlength(ch)))
    return out


def stamp(shape, mask, center, angle=0.0):
    """Cover (0..1) on a picture of `shape` of a SCALE times enlarged mask, turned by angle and centred on a point."""
    h, w = shape
    big = Image.new("L", (w * SCALE, h * SCALE))
    turned = mask.rotate(angle, resample=Image.BICUBIC, expand=True)
    big.paste(turned, (int(center[0] * SCALE - turned.width / 2), int(center[1] * SCALE - turned.height / 2)))
    return np.asarray(big.resize((w, h), Image.BOX), float) / 255


def curve(points):
    """The circle or line through three points, as a function of 0..1 -> (x, y, angle in degrees)."""
    a, b, c = (np.array(p, float) for p in points)
    ctrl = 2 * b - (a + c) / 2

    def at(t):
        p = (1 - t) ** 2 * a + 2 * t * (1 - t) * ctrl + t ** 2 * c
        d = 2 * (1 - t) * (ctrl - a) + 2 * t * (c - ctrl)
        return p[0], p[1], -np.degrees(np.arctan2(d[1], d[0]))
    return at


def along(img, points, text, font, size, colors, edge=None, width=1.0, gap=0.0, clip=None, sharp=0.0):
    """Letters along a curve, spread evenly from its first to its last point (their centres). colors: one per letter, in
    turn. edge: colour of an outline `width` pixels wide. clip: mask of the pixels that may change."""
    at = curve(points)
    marks = np.linspace(0, 1, 400)
    way = np.array([at(t)[:2] for t in marks])
    run = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))))
    gs = glyphs(font, size, text)
    adv = [g[4] / SCALE + gap for g in gs]
    mids = np.cumsum(adv) - np.array(adv) / 2
    mids = (mids - mids[0]) / (mids[-1] - mids[0]) * run[-1]
    shape = img.shape[:2]
    caps = max(g[1].height for g in gs)
    layers = []
    for (ch, m, x0, y0, _), s, color in zip(gs, mids, (colors * len(text))[:len(text)]):
        if ch == " ":
            continue
        x, y, angle = at(np.interp(s, run, marks))
        pad = int(np.ceil(width * SCALE)) + 2
        # keep the base line: the letter stays at its height above it, measured from the middle of a capital
        big = Image.new("L", (m.width + 2 * pad, caps + 2 * pad))
        big.paste(m, (pad, pad + caps + y0))
        layers.append((big, (x, y), angle, color))
    limit = np.ones(shape) if clip is None else clip.astype(float)

    def cover(mask, p, angle):
        c = stamp(shape, mask, p, angle)
        return np.clip((c - 0.5) * (1 + 4 * sharp) + 0.5, 0, 1) * limit
    if edge is not None:
        for m, p, angle, _ in layers:
            paint(img, cover(fat(m, width * SCALE), p, angle), edge)
    for m, p, angle, color in layers:
        paint(img, cover(m, p, angle), color)


def fat(mask, r):
    """The mask grown by r pixels, round corners."""
    r = int(round(r))
    a = np.asarray(mask) > 127
    h, w = a.shape
    # how far each pixel is from the nearest set one in its row; then every row reaches up and down by the circle
    x = np.arange(w, dtype=np.int32)
    left = np.maximum.accumulate(np.where(a, x, -4 * w), axis=1)
    right = np.minimum.accumulate(np.where(a, x, 5 * w)[:, ::-1], axis=1)[:, ::-1]
    far = np.minimum(np.minimum(x - left, right - x), 32767).astype(np.int16)
    out = a.copy()
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        out[max(0, dy):h - max(0, -dy)] |= far[max(0, -dy):h - max(0, dy)] <= dx
    return Image.fromarray((out * 255).astype(np.uint8))


def typical(img, mask):
    """The median colour under a mask."""
    return np.median(img[mask], axis=0)
