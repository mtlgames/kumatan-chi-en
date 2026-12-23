"""nitro.py: the graphics files as editable objects: X(data) reads, .save() writes. Formats: docs/re/graphics.md.

With no edits save() gives the same bytes (tests/test_build.py), so any difference in a build is an edit. Colours stay
raw 15-bit values here; gfx.py turns them into pictures."""
import struct

import numpy as np


def unpack4(raw):
    """4 bpp bytes -> one value per pixel (low nibble first)."""
    a = np.frombuffer(raw, np.uint8)
    return np.stack((a & 15, a >> 4), axis=1).tobytes()


def pack4(px):
    a = np.frombuffer(bytes(px), np.uint8)
    if a.size % 2 or (a > 15).any():
        raise ValueError("4 bpp pixels must be 0-15 and even in number")
    return (a[::2] | a[1::2] << 4).tobytes()


class Nitro:
    """Header and blocks of a standard Nitro file. blocks: [[tag, body]], body without the 8-byte block header."""

    def __init__(self, data):
        self.magic, self.bom, self.version, size, head, n = struct.unpack_from("<4sHHIHH", data)
        if size != len(data) or head != 16 or self.bom != 0xFEFF:
            raise ValueError(f"unexpected Nitro header in {self.magic}")
        self.blocks, pos = [], head
        for _ in range(n):
            tag, size = struct.unpack_from("<4sI", data, pos)
            self.blocks.append([tag, bytes(data[pos + 8:pos + size])])
            pos += size
        if pos != len(data):
            raise ValueError(f"{len(data) - pos} bytes after the last block")

    def main(self, tag):
        """Body of the first block, which must be `tag`."""
        if self.blocks[0][0] != tag:
            raise ValueError(f"{self.blocks[0][0]} where {tag} was expected")
        return self.blocks[0][1]

    def save(self):
        body = b"".join(struct.pack("<4sI", tag, 8 + len(b)) + b for tag, b in self.blocks)
        return struct.pack("<4sHHIHH", self.magic, self.bom, self.version, 16 + len(body), 16, len(self.blocks)) + body


class Ncgr(Nitro):
    """Tiles or bitmap. data: the raw pixels; h, w in tiles (0xFFFF: not set)."""

    def __init__(self, raw):
        super().__init__(raw)
        body = self.main(b"RAHC")
        self.h, self.w, self.depth, self.vram, self.flags, size, ptr = struct.unpack_from("<HHIIIII", body)
        if ptr != 24 or size != len(body) - ptr:
            raise ValueError("unexpected tile block")
        self.bpp = 8 if self.depth == 4 else 4
        self.linear = bool(self.flags & 0xFF)
        self.data = body[ptr:]

    def pixels(self):
        """Palette numbers, one byte per pixel, in file order."""
        return self.data if self.bpp == 8 else unpack4(self.data)

    def set_pixels(self, px):
        data = bytes(px) if self.bpp == 8 else pack4(px)
        if len(data) != len(self.data):
            raise ValueError(f"{len(data)} bytes of pixels, the file holds {len(self.data)}")
        self.data = data

    def save(self):
        self.blocks[0][1] = struct.pack("<HHIIIII", self.h, self.w, self.depth, self.vram, self.flags,
                                        len(self.data), 24) + self.data
        return super().save()


class Nclr(Nitro):
    """Palette. colors: raw 15-bit values."""

    def __init__(self, raw):
        super().__init__(raw)
        body = self.main(b"TTLP")
        self.depth, self.ext, self.size, ptr = struct.unpack_from("<IIII", body)
        if ptr != 16:
            raise ValueError("unexpected palette block")
        self.colors = list(struct.unpack(f"<{(len(body) - 16) // 2}H", body[16:]))

    def save(self):
        self.blocks[0][1] = (struct.pack("<IIII", self.depth, self.ext, self.size, 16)
                             + struct.pack(f"<{len(self.colors)}H", *self.colors))
        return super().save()


class Nscr(Nitro):
    """Screen. w, h in pixels; entries: tile (bits 0-9), hflip 0x400, vflip 0x800, palette (bits 12-15)."""

    def __init__(self, raw):
        super().__init__(raw)
        body = self.main(b"NRCS")
        self.w, self.h, self.colormode, self.kind, size = struct.unpack_from("<HHHHI", body)
        if size != len(body) - 12:
            raise ValueError("unexpected screen block")
        self.entries = list(struct.unpack(f"<{size // 2}H", body[12:]))

    def save(self):
        self.blocks[0][1] = (struct.pack("<HHHHI", self.w, self.h, self.colormode, self.kind, 2 * len(self.entries))
                             + struct.pack(f"<{len(self.entries)}H", *self.entries))
        return super().save()


class Ncer(Nitro):
    """Cell bank. cells: [[extra, [(attr0, attr1, attr2)]]]; extra is the cell's own attribute word and bounds, raw.

    Cells may change their number of sprites: offsets are worked out again."""

    def __init__(self, raw):
        super().__init__(raw)
        body = self.main(b"KBEC")
        count, self.attr, ptr, self.mapping, *zero = struct.unpack_from("<HHIIIII", body)
        if ptr != 24 or any(zero):
            raise ValueError("unexpected cell block")
        step = 16 if self.attr & 1 else 8
        oam, pos = ptr + count * step, 0
        self.cells = []
        for i in range(count):
            n, flags, off = struct.unpack_from("<HHI", body, ptr + i * step)
            if off != pos:
                raise ValueError(f"cell {i}: sprites not in order")
            sprites = [struct.unpack_from("<HHH", body, oam + off + 6 * k) for k in range(n)]
            self.cells.append([(flags, body[ptr + i * step + 8:ptr + (i + 1) * step]), sprites])
            pos += 6 * n

    def save(self):
        heads, oam = b"", b""
        for (flags, bounds), sprites in self.cells:
            heads += struct.pack("<HHI", len(sprites), flags, len(oam)) + bounds
            oam += b"".join(struct.pack("<HHH", *s) for s in sprites)
        body = struct.pack("<HHIIIII", len(self.cells), self.attr, 24, self.mapping, 0, 0, 0) + heads + oam
        self.blocks[0][1] = body + bytes(-len(body) % 4)
        return super().save()


class Ftx:
    """Texture pack. textures: [Texture]; the .mbs beside it cuts them into parts by position."""

    class Texture:
        def __init__(self, name, stamp, w, h, colors, data):
            self.name, self.stamp, self.w, self.h, self.colors, self.data = name, stamp, w, h, colors, data

        def pixels(self):
            return unpack4(self.data)

        def set_pixels(self, px):
            if len(px) != self.w * self.h:
                raise ValueError(f"{len(px)} pixels for {self.w}x{self.h}")
            self.data = pack4(px)

    def __init__(self, raw):
        magic, size, head, n = struct.unpack_from("<4sIII", raw)
        if magic != b"FTEX":
            raise ValueError("not a FTEX file")
        names, stamps, chunks, pos = [], [], [], head
        for i in range(n):
            e = 0x20 + 0x30 * i
            names.append(bytes(raw[e:e + 32]).rstrip(b"\0"))
            stamps.append(bytes(raw[e + 40:e + 48]))
            tag, length, start = struct.unpack_from("<4sII", raw, pos)
            if tag != b"FTX0" or start != 64:
                raise ValueError(f"unexpected header of {names[-1]}")
            chunks.append(bytes(raw[pos + 64:pos + 64 + length]))
            pos += 64 + length
        if pos != head + size:
            raise ValueError("unexpected FTEX size")
        self.tail = bytes(raw[pos:])
        self.list_name, self.list_stamp, tib = names[0], stamps[0], chunks[0]
        if struct.unpack_from("<4sI8s", tib) != (b"BIT@", n - 1, b"TEXTURES"):
            raise ValueError("unexpected texture list")
        self.textures = []
        for i in range(n - 1):
            w, h, one, tag = struct.unpack_from("<HHI8s", tib, 16 + 48 * i)
            if one != 1 or tag != b"PALETTES" or w * h // 2 != len(chunks[i + 1]):
                raise ValueError(f"unexpected texture {names[i + 1]}")
            colors = list(struct.unpack_from("<16H", tib, 32 + 48 * i))
            self.textures.append(self.Texture(names[i + 1], stamps[i + 1], w, h, colors, chunks[i + 1]))

    def save(self):
        tib = struct.pack("<4sI8s", b"BIT@", len(self.textures), b"TEXTURES")
        for t in self.textures:
            tib += struct.pack("<HHI8s16H", t.w, t.h, 1, b"PALETTES", *t.colors)
        parts = [(self.list_name, self.list_stamp, tib)] + [(t.name, t.stamp, t.data) for t in self.textures]
        # the index has each part's real size, the part's own header the size padded to 64
        index = b"".join(struct.pack("<32sII8s", name, 0, len(d), stamp) for name, stamp, d in parts)
        padded = [d + bytes(-len(d) % 64) for _, _, d in parts]
        body = b"".join(struct.pack("<4sII52x", b"FTX0", len(d), 64) + d for d in padded)
        index += bytes(-(32 + len(index)) % 64)
        return struct.pack("<4sIII16x", b"FTEX", len(body), 32 + len(index), len(parts)) + index + body + self.tail


class Banner:
    """The DS menu's icon and titles. titles: six strings, Japanese, English, French, German, Italian, Spanish."""

    def __init__(self, raw):
        self.version, crc = struct.unpack_from("<HH", raw)
        if self.version != 1 or len(raw) != 0x840 or crc != crc16(raw[0x20:]):
            raise ValueError("unexpected banner")
        self.head, self.icon = bytes(raw[4:0x20]), bytes(raw[0x20:0x240])
        self.titles = [bytes(raw[o:o + 256]).decode("utf-16-le").rstrip("\0") for o in range(0x240, 0x840, 256)]

    def save(self):
        body = self.icon
        for t in self.titles:
            t = t.encode("utf-16-le")
            if len(t) > 254:
                raise ValueError("a banner title holds 127 characters")
            body += t.ljust(256, b"\0")
        return struct.pack("<HH", self.version, crc16(body)) + self.head + body


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = crc >> 1 ^ (0xA001 if crc & 1 else 0)
    return crc
