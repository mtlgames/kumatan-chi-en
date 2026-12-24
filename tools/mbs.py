"""mbs.py: read the .mbs files that cut a texture pack (.ftx) into parts and place them on screen. Read only: a redraw has
to stay inside these rectangles.

  python -X utf8 tools/mbs.py title01_mone [..]             the rectangles of the texture
  python -X utf8 tools/mbs.py --draw OUT.png NAME [--quads 4,28 | --frames 3,9] [--en] [--zoom 2]
        the animation frames that show one of these rectangles, each size of group once; --en: with the redraws

Header (little endian): 0x3C u16 counts (colours, texture quads, screen quads, layers), 0x4C u16 frames; u32 offsets of
the tables: 0x54 colours, 0x58 texture quads, 0x5C screen quads, 0x64 layers, 0x6C frames. A quad is six points of two
f32: centre, four corners, first corner again. A layer (12 bytes) has flags (+0; 4: a shape in one colour, no texture),
its texture (+3, u8), texture quad (+4), colour (+8) and screen quad (+10), and lies over the layers before it; a frame (24 bytes) has a box in f32, its first layer (+16, u32) and their number (+20, u16)."""
import argparse
import struct
import sys

import numpy as np


def quads(raw, at, n):
    return [struct.unpack_from("<12f", raw, at + 48 * i) for i in range(n)]


def box(q):
    xs, ys = q[2:10:2], q[3:10:2]
    return min(xs), min(ys), max(xs), max(ys)


class Mbs:
    def __init__(self, raw):
        if raw[:4] != b"FMBS":
            raise ValueError("not a FMBS file")
        _, tex, screen, layers = struct.unpack_from("<4H", raw, 0x3C)
        frames = struct.unpack_from("<H", raw, 0x4C)[0]
        self.colors_at, at_tex, at_screen = struct.unpack_from("<3I", raw, 0x54)
        at_layers, at_frames = struct.unpack_from("<I", raw, 0x64)[0], struct.unpack_from("<I", raw, 0x6C)[0]
        self.tex, self.screen = quads(raw, at_tex, tex), quads(raw, at_screen, screen)
        self.layers = [struct.unpack_from("<6H", raw, at_layers + 12 * i) for i in range(layers)]
        self.frames = []
        for i in range(frames):
            first, count = struct.unpack_from("<IH", raw, at_frames + 24 * i + 16)
            self.frames.append(self.layers[first:first + count])

    def draw(self, frame, sheets, zoom=1):
        """The frame as an RGBA picture; sheets: RGBA pictures of the textures."""
        from PIL import Image, ImageDraw
        parts = [(self.tex[la[2]], self.screen[la[5]], la[1] >> 8, la[0] & 4) for la in self.frames[frame]]
        boxes = [box(p[1]) for p in parts]
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        size = [int(np.ceil((max(b[k + 2] for b in boxes) - (x0, y0)[k]) * zoom)) + 1 for k in (0, 1)]
        out = Image.new("RGBA", size)
        for t, s, sheet, plain in parts:
            if plain:  # shape in one colour; its colour table is not read here
                ImageDraw.Draw(out).polygon([((s[2 + 2 * k] - x0) * zoom, (s[3 + 2 * k] - y0) * zoom) for k in range(4)],
                                            fill=(200, 200, 200, 255))
                continue
            a =np.array([[(s[2 + 2 * k] - x0) * zoom, (s[3 + 2 * k] - y0) * zoom, 1] for k in range(3)])
            if abs(np.linalg.det(a)) < 1e-6:
                continue
            m = np.linalg.solve(a, np.array([[t[2 + 2 * k], t[3 + 2 * k]] for k in range(3)])).T
            piece = sheets[sheet].transform(size, Image.AFFINE, m.flatten(), Image.NEAREST)
            x = [int(v) for v in box(s)]
            keep = Image.new("L", size)
            keep.paste(255, [int((v - o) * zoom) for v, o in zip(x, (x0, y0, x0, y0))])
            piece.putalpha(Image.fromarray(np.minimum(np.asarray(piece.getchannel("A")), np.asarray(keep))))
            out = Image.alpha_composite(out, piece)
        return out


def sheets(ftx):
    """The textures of an open Ftx as RGBA pictures."""
    from PIL import Image
    from picture import rgb
    out = []
    for t in ftx.textures:
        px = np.frombuffer(t.pixels(), np.uint8).reshape(t.h, t.w)
        art = np.dstack([rgb(t.colors)[px], np.where(px > 0, 255, 0)]).astype(np.uint8)
        out.append(Image.fromarray(art, "RGBA"))
    return out


def main():
    import gfx
    from nitro import Ftx
    from PIL import Image
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--draw")
    ap.add_argument("--quads", default="")
    ap.add_argument("--frames", default="")
    ap.add_argument("--en", action="store_true")
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    for name in a.names:
        m = Mbs((gfx.DATA / f"{name}.mbs").read_bytes())
        if not a.draw:
            print(f"{name}: {len(m.tex)} texture quads, {len(m.screen)} screen quads, {len(m.frames)} frames")
            for i, q in enumerate(m.tex):
                print(i, *(f"{v:g}" for v in box(q)))
            continue
        ftx = Ftx((gfx.DATA / f"{name}.ftx").read_bytes())
        if a.en:
            import textures
            ftx = textures.paint({p.name.lower(): p.read_bytes() for p in gfx.DATA.glob("*.ftx")})[f"{name}.ftx"]
        want, seen, pick = {int(q) for q in a.quads.split(",") if q}, {}, []
        for i, f in enumerate(m.frames):
            used = tuple(sorted(la[2] for la in f))
            if f and (not want or want & set(used)) and used not in seen:
                seen[used] = i
        pick = [int(v) for v in a.frames.split(",") if v] or sorted(seen.values())
        items = [(str(i), m.draw(i, sheets(ftx), a.zoom)) for i in pick]
        gfx.contact([(n, Image.alpha_composite(Image.new("RGBA", p.size, (90, 110, 150, 255)), p).convert("RGB"))
                     for n, p in items], a.draw)
        print(f"{len(items)} frames in {a.draw}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
