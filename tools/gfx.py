"""gfx.py: draw the game's graphics files as PNGs (formats: docs/re/graphics.md). Reading only; phase 6 adds re-import.

  python -X utf8 tools/gfx.py all OUTDIR        every .NSCR, .NCER cell bank, bare .NCGR and .ftx texture
  python -X utf8 tools/gfx.py one NAME OUTDIR   the same for the files whose name starts with NAME

Reads work/unpacked/data (tools/unpack.py). Transparent pixels come out magenta."""
import re
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

DATA = Path(__file__).resolve().parents[1] / "work" / "unpacked" / "data"
CLEAR = (255, 0, 255)
SIZES = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
         2: [(8, 16), (8, 32), (16, 32), (32, 64)]}


def rgb(c):
    return tuple((v << 3) | (v >> 2) for v in (c & 31, c >> 5 & 31, c >> 10 & 31))


def palette(raw):
    return [rgb(c) for c in struct.unpack(f"<{len(raw) // 2}H", raw[:len(raw) // 2 * 2])]


def block(data, tag):
    i = data.find(tag)
    return None if i < 0 else i


class Ncgr:
    def __init__(self, data):
        o = block(data, b"RAHC")
        self.h, self.w, depth, self.vram, self.flags, size, ptr = struct.unpack_from("<HHIIIII", data, o + 8)
        self.bpp = 8 if depth == 4 else 4
        self.data = data[o + 8 + ptr:o + 8 + ptr + size]
        self.linear = bool(self.flags & 0xFF)

    def pixels(self):
        if self.bpp == 8:
            return self.data
        return bytes(v for b in self.data for v in (b & 15, b >> 4))


def nclr(data):
    o = block(data, b"TTLP")
    size, ptr = struct.unpack_from("<II", data, o + 16)
    start = o + 8 + ptr
    end = min(o + struct.unpack_from("<I", data, o + 4)[0], len(data))
    return palette(data[start:end])


def draw_bg(ch, pal, scr):
    o = block(scr, b"NRCS")
    w, h, _, _, size = struct.unpack_from("<HHHHI", scr, o + 8)
    ents = struct.unpack_from(f"<{size // 2}H", scr, o + 20)
    px = ch.pixels()
    img = Image.new("RGB", (w, h), CLEAR)
    out = img.load()
    for n, e in enumerate(ents[:w * h // 64]):
        # screens wider than 256 are stored as 32x32 blocks
        bx, by = n // 1024 % max(1, w // 256), n // 1024 // max(1, w // 256)
        x0, y0 = (bx * 32 + n % 32) * 8, (by * 32 + n % 1024 // 32) * 8
        base = (e & 0x3FF) * 64
        sub = 0 if ch.bpp == 8 else (e >> 12) * 16
        for y in range(8):
            for x in range(8):
                i = base + (7 - y if e & 0x800 else y) * 8 + (7 - x if e & 0x400 else x)
                v = px[i] if i < len(px) else 0
                if v and x0 + x < w and y0 + y < h and sub + v < len(pal):
                    out[x0 + x, y0 + y] = pal[sub + v]
    return img


def cells(data):
    """[[(x, y, w, h, tile, palette, hflip, vflip)]] for each cell of an NCER, and its mapping mode."""
    o = block(data, b"KBEC")
    count, attr, ptr, mapping = struct.unpack_from("<HHII", data, o + 8)
    step = 16 if attr & 1 else 8
    base = o + 8 + ptr
    oam = base + count * step
    out = []
    for i in range(count):
        n, _, off = struct.unpack_from("<HHI", data, base + i * step)
        cell = []
        for k in range(n):
            a0, a1, a2 = struct.unpack_from("<HHH", data, oam + off + 6 * k)
            w, h = SIZES[a0 >> 14][a1 >> 14]
            y, x = a0 & 0xFF, a1 & 0x1FF
            aff = a0 & 0x100
            cell.append((x - 512 if x > 255 else x, y - 256 if y > 127 else y, w, h, a2 & 0x3FF, a2 >> 12,
                         bool(a1 & 0x1000) and not aff, bool(a1 & 0x2000) and not aff))
        out.append(cell)
    return out, mapping


def draw_cell(ch, pal, cell, mapping):
    x0, y0 = min(c[0] for c in cell), min(c[1] for c in cell)
    x1, y1 = max(c[0] + c[2] for c in cell), max(c[1] + c[3] for c in cell)
    img = Image.new("RGB", (x1 - x0, y1 - y0), CLEAR)
    out = img.load()
    px = ch.pixels()
    unit = 32 << (mapping if mapping < 4 else 0)  # bytes per tile number in 1D mapping
    for x, y, w, h, tile, sub, hf, vf in reversed(cell):
        base = tile * unit * (1 if ch.bpp == 8 else 2)
        sub = 0 if ch.bpp == 8 else sub * 16
        for py in range(h):
            for qx in range(w):
                sx, sy = w - 1 - qx if hf else qx, h - 1 - py if vf else py
                if mapping >= 4:  # 2D: the bank is one wide sheet
                    tw = 32 if ch.bpp == 4 else 16
                    t = tile // (1 if ch.bpp == 4 else 2) + sx // 8 + sy // 8 * tw
                    i = t * 64 + sy % 8 * 8 + sx % 8
                elif ch.linear:
                    i = base + sy * w + sx
                else:
                    i = base + (sy // 8 * (w // 8) + sx // 8) * 64 + sy % 8 * 8 + sx % 8
                v = px[i] if i < len(px) else 0
                if v and sub + v < len(pal):
                    out[x - x0 + qx, y - y0 + py] = pal[sub + v]
    return img


def draw_tiles(ch, pal, width=256):
    px = ch.pixels()
    n = len(px)
    h = -(-n // width)
    img = Image.new("RGB", (width, -(-h // 8) * 8), CLEAR)
    out = img.load()
    for i, v in enumerate(px):
        if ch.linear:
            x, y = i % width, i // width
        else:
            t = i // 64
            x, y = t % (width // 8) * 8 + i % 8, t // (width // 8) * 8 + i % 64 // 8
        if v and v < len(pal):
            out[x, y] = pal[v]
    return img


def ftx(data):
    """[(name, image)] for each 4bpp texture of a .ftx."""
    _, _, hdr, n = struct.unpack_from("<4sIII", data)
    names, chunks, pos = [], [], hdr
    for i in range(n):
        names.append(data[0x20 + 0x30 * i:0x40 + 0x30 * i].split(b"\0")[0].decode())
        _, size, head = struct.unpack_from("<4sII", data, pos)
        chunks.append(data[pos + head:pos + head + size])
        pos += head + size
    tib, out = chunks[0], []
    for i in range(struct.unpack_from("<I", tib, 4)[0]):
        w, h = struct.unpack_from("<HH", tib, 16 + 48 * i)
        pal = palette(tib[16 + 48 * i + 16:16 + 48 * i + 48])
        img = Image.new("RGB", (w, h), CLEAR)
        img.putdata([pal[v] if v else CLEAR for b in chunks[i + 1][:w * h // 2] for v in (b & 15, b >> 4)])
        out.append((names[i + 1], img))
    return out


def contact(items, path, cols_px=1000):
    """Items [(label, image)] packed left to right onto one sheet."""
    pos, x, y, row = [], 0, 0, 0
    for label, img in items:
        w = max(img.width, 7 * len(label)) + 6
        if x and x + w > cols_px:
            x, y, row = 0, y + row, 0
        pos.append((x, y))
        x, row = x + w, max(row, img.height + 18)
    out = Image.new("RGB", (cols_px, y + row), (60, 60, 60))
    d = ImageDraw.Draw(out)
    for (label, img), (px, py) in zip(items, pos):
        d.text((px + 1, py), label, fill=(255, 255, 0))
        out.paste(img, (px + 1, py + 13))
    out.save(path)


def main():
    mode = sys.argv[1]
    want, out = ("", Path(sys.argv[2])) if mode == "all" else (sys.argv[2], Path(sys.argv[3]))
    out.mkdir(parents=True, exist_ok=True)
    files = {p.name.lower(): p for p in DATA.iterdir() if p.name.startswith(want)}
    every = {p.name.lower(): p for p in DATA.iterdir()}

    def owner(stem, ext):
        """The file `stem` belongs to: same name, else the longest name it starts with."""
        if ext == ".nclr":
            stem = re.sub(r"^(road|ground)_bg_\d(.)$", r"\1_bg_\2", stem)
            if stem.startswith("gui_cell_") and stem + ext not in every:
                stem = "gui_cell01a"
        while stem:
            if stem + ext in every:
                return every[stem + ext].read_bytes()
            stem = stem[:-1]
        return None

    used = set()
    for name, p in sorted(files.items()):
        stem, ext = name.rsplit(".", 1)
        if ext not in ("nscr", "ncer", "ftx"):
            continue
        if ext == "ftx":
            for label, img in ftx(p.read_bytes()):
                img.save(out / f"{stem}-{label}.png")
            continue
        ch, pal = owner(stem, ".ncgr"), owner(stem, ".nclr")
        if not ch or not pal:
            print("no tiles or palette for", p.name)
            continue
        ch, pal = Ncgr(ch), nclr(pal)
        if ext == "nscr":
            draw_bg(ch, pal, p.read_bytes()).save(out / f"{stem}.png")
        else:
            cs, mapping = cells(p.read_bytes())
            contact([(str(i), draw_cell(ch, pal, c, mapping)) for i, c in enumerate(cs) if c], out / f"{stem}-cells.png")
            print(stem, "mapping", mapping, "cells", len(cs))
        used.add(stem)
    for name, p in sorted(files.items()):
        stem, ext = name.rsplit(".", 1)
        if ext == "ncgr" and not any(u.startswith(stem) for u in used):
            draw_tiles(Ncgr(p.read_bytes()), nclr(owner(stem, ".nclr"))).save(out / f"{stem}-tiles.png")
            print("tiles only", stem)
    return 0


if __name__ == "__main__":
    sys.exit(main())
