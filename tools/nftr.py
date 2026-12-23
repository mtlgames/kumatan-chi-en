"""nftr.py: read and write a Nintendo NFTR font: cell size, bit depth, widths, character map, glyph pixels.

`python -X utf8 tools/nftr.py FONT.nftr [--sheet OUT.png] [--text STR]` prints a summary and draws the glyphs."""
import struct
import sys
from pathlib import Path


class Nftr:
    def __init__(self, data):
        self.data = data
        if data[:4] != b"RTFN":
            raise ValueError("not an NFTR font")
        self.version, _, hdr, self.n_blocks = struct.unpack_from("<HIHH", data, 6)
        f = data.index(b"FNIF", hdr)
        self.finf = f
        (_, self.type, self.line_feed, self.alter, left, glyph_w, char_w, self.encoding,
         glyph, width, cmap) = struct.unpack_from("<IBBHbBBBIII", data, f + 4)
        self.default_width = (left, glyph_w, char_w)
        # pointers in FINF point 8 past each block's start
        g = glyph - 8
        (_, _, self.cell_w, self.cell_h, self.cell_size, self.baseline, self.max_width, self.bpp,
         self.rotation) = struct.unpack_from("<4sIBBHbBBB", data, g)
        self.glyph_start = g + 16
        size = struct.unpack_from("<I", data, g + 4)[0]
        self.n_glyphs = (size - 16) // self.cell_size
        self.glyphs = [bytes(data[self.glyph_start + i * self.cell_size:self.glyph_start + (i + 1) * self.cell_size])
                       for i in range(self.n_glyphs)]
        self.widths = {}
        self.width_runs = []  # (first, last) glyph of each width block
        while width:
            first, last, nxt = struct.unpack_from("<HHI", data, width)
            self.width_runs.append((first, last))
            for i in range(first, last + 1):
                self.widths[i] = struct.unpack_from("<bBB", data, width + 8 + 3 * (i - first))
            width = nxt
        self.map = {}
        self.maps = []  # (first, last, kind, {code: glyph}) of each map block; save() writes these
        self.cmaps = []
        while cmap:
            first, last, kind, _, nxt = struct.unpack_from("<HHHHI", data, cmap)
            p = cmap + 12
            if kind == 0:
                base = struct.unpack_from("<H", data, p)[0]
                pairs = {c: base + c - first for c in range(first, last + 1)}
            elif kind == 1:
                v = struct.unpack_from(f"<{last - first + 1}H", data, p)
                pairs = {first + i: g for i, g in enumerate(v) if g != 0xFFFF}
            else:
                n = struct.unpack_from("<H", data, p)[0]
                v = struct.unpack_from(f"<{2 * n}H", data, p + 2)
                pairs = dict(zip(v[::2], v[1::2]))
            self.maps.append((first, last, kind, pairs))
            self.cmaps.append((first, last, kind, len(pairs)))
            for c, i in pairs.items():
                self.map.setdefault(c, i)
            cmap = nxt

    def char(self, code):
        """The character for a font code (encoding 0 utf8, 1 utf16, 2 sjis, 3 cp1252)."""
        if self.encoding == 1:
            return chr(code)
        raw = bytes([code]) if code < 256 else code.to_bytes(2, "big")
        return raw.decode("cp932" if self.encoding == 2 else "cp1252", "replace")

    def save(self):
        """The font file, built from the fields, glyphs, widths, width_runs and maps."""
        def block(tag, body):
            body += bytes(-len(body) % 4)
            return struct.pack("<4sI", tag, len(body) + 8) + body
        finf_size = struct.unpack_from("<I", self.data, self.finf + 4)[0]
        pos = 16 + finf_size
        glyph_at = pos + 8
        out = [block(b"PLGC", struct.pack("<BBHbBBB", self.cell_w, self.cell_h, self.cell_size, self.baseline,
                                          self.max_width, self.bpp, self.rotation) + b"".join(self.glyphs))]
        pos += len(out[0])
        width_at = pos + 8

        def chain(tag, bodies):  # each body starts after its "next block" pointer: (before, after)
            nonlocal pos
            for i, (before, after) in enumerate(bodies):
                size = len(block(tag, before + bytes(4) + after))
                nxt = pos + size + 8 if i + 1 < len(bodies) else 0
                out.append(block(tag, before + struct.pack("<I", nxt) + after))
                pos += size
        chain(b"HDWC", [(struct.pack("<HH", a, b), b"".join(struct.pack("<bBB", *self.widths[i]) for i in range(a, b + 1)))
                        for a, b in self.width_runs])
        cmap_at = pos + 8
        bodies = []
        for first, last, kind, pairs in self.maps:
            if kind == 0:
                body = struct.pack("<H", pairs[first])
            elif kind == 1:
                body = b"".join(struct.pack("<H", pairs.get(c, 0xFFFF)) for c in range(first, last + 1))
            else:
                body = struct.pack("<H", len(pairs)) + b"".join(struct.pack("<HH", *p) for p in pairs.items())
            bodies.append((struct.pack("<HHHH", first, last, kind, 0), body))
        chain(b"PAMC", bodies)
        finf = struct.pack("<BBHbBBBIII", self.type, self.line_feed, self.alter, *self.default_width, self.encoding,
                           glyph_at, width_at, cmap_at)
        finf += self.data[self.finf + 8 + len(finf):self.finf + finf_size]  # version 1.2 fonts have four more bytes
        body = struct.pack("<4sI", b"FNIF", finf_size) + finf + b"".join(out)
        return struct.pack("<4sHHIHH", b"RTFN", 0xFEFF, self.version, 16 + len(body), 16, 1 + len(out)) + body

    def pixels(self, i):
        """Rows of palette values for glyph i."""
        bits = int.from_bytes(self.glyphs[i], "big")
        n = self.cell_size * 8
        out = []
        for y in range(self.cell_h):
            row = []
            for x in range(self.cell_w):
                k = (y * self.cell_w + x + 1) * self.bpp
                row.append((bits >> (n - k)) & ((1 << self.bpp) - 1))
            out.append(row)
        return out


def sheet(font, codes, path, cols=32, zoom=2):
    from PIL import Image
    w, h = font.cell_w + 2, font.cell_h + 2
    rows = (len(codes) + cols - 1) // cols
    img = Image.new("L", (cols * w, max(1, rows) * h), 90)
    top = (1 << font.bpp) - 1
    for n, c in enumerate(codes):
        for y, row in enumerate(font.pixels(font.map[c])):
            for x, v in enumerate(row):
                img.putpixel((n % cols * w + 1 + x, n // cols * h + 1 + y), 255 - 255 * v // top)
    img.resize((img.width * zoom, img.height * zoom), Image.NEAREST).save(path)


def main():
    font = Nftr(Path(sys.argv[1]).read_bytes())
    print(f"version {font.version:#x} encoding {font.encoding} cell {font.cell_w}x{font.cell_h} {font.bpp}bpp "
          f"baseline {font.baseline} line {font.line_feed} rotation {font.rotation} default {font.default_width} "
          f"alter {font.alter} glyphs {font.n_glyphs} codes {len(font.map)}")
    print("cmaps", len(font.cmaps), font.cmaps[:12])
    print("widths", len(font.widths), sorted(set(font.widths.values()))[:20])
    codes = sorted(font.map)
    print("below 0x100:", "".join(font.char(c) for c in codes if 0x20 <= c < 0x100))
    if "--sheet" in sys.argv:
        sheet(font, codes, sys.argv[sys.argv.index("--sheet") + 1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
