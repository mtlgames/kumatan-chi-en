"""captions.py: English captions for the opening movie. The Japanese ones are part of the video, so the English ones go on
the bottom screen, as sprites over its still picture. Text and times: gfx/captions.tsv (from, to: video frames since the
movie began, 60 a second). engine.py puts block() into the game and shows each caption by the movie's own clock.

  python -X utf8 tools/captions.py OUT.png       all captions in one picture"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import picture as P

TABLE = Path(__file__).resolve().parents[1] / "gfx" / "captions.tsv"
FONT, SIZE, LINE = "LilitaOne-Regular.ttf", 14, 16
TICKS = 4.2743           # the movie's clock counts blocks of sound: this many for each video frame
# Sprite memory the bottom screen leaves free while a movie runs, KiB 54 to 64, and a free palette (docs/re/engine.md)
VRAM, TILE, PALETTE = 0x0660D800, 0xD800 // 128, 15
W, H = 64, 32            # one sprite; a caption is up to 4 x 2 of them
SPRITES = 8
MIDDLE = 128, 112        # of the caption on the bottom screen
COLORS = [(0, 0, 0), (255, 255, 247), (123, 57, 24), (189, 156, 132)]  # none, letters, outline, between the two


def rows():
    lines = TABLE.read_text(encoding="utf-8").splitlines()[1:]
    return [(int(a), int(b), jp, en) for a, b, jp, en in (ln.split("\t") for ln in lines)]


def draw(text):
    """The caption as colour numbers 0-3, a whole number of sprites wide and high."""
    lines = [P.glyphs(FONT, SIZE, ln) for ln in text.split("[n]")]
    widths = [sum(g[4] for g in gs) / P.SCALE for gs in lines]
    across, down = -(-int(max(widths) + 4) // W), -(-len(lines) * LINE // H)
    if across * down > SPRITES or across > 4:
        raise ValueError(f"caption too large: {text}")
    w, h, s = across * W, down * H, P.SCALE
    big = Image.new("L", (w * s, h * s))
    top = (h - len(lines) * LINE) // 2
    for i, (gs, width) in enumerate(zip(lines, widths)):
        x, base = (w - width) / 2 * s, (top + i * LINE + 13) * s
        for _, m, x0, y0, step in gs:
            big.paste(255, (int(x + x0), int(base + y0)), m)
            x += step
    small = [np.asarray(m.resize((w, h), Image.BOX), float) / 255 for m in (big, P.fat(big, 1.3 * s))]
    out = np.where(small[1] > 0.45, 2, 0)
    out[small[0] > 0.35] = 3
    out[small[0] > 0.65] = 1
    return out


def picture(text):
    """What the game's routine takes: number of sprites, their two OAM words each, the header of BIOS call 10 (2 bits a
    pixel to 4), the pixels."""
    px = draw(text)
    h, w = px.shape
    x0, y0 = MIDDLE[0] - w // 2, MIDDLE[1] - h // 2
    oam, data = [], bytearray()
    for y in range(0, h, H):
        for x in range(0, w, W):
            oam += [0x4000 | y0 + y | (0xC000 | x0 + x) << 16, TILE + len(oam) * 4 | PALETTE << 12]
            tiles = px[y:y + H, x:x + W].reshape(H // 8, 8, W // 8, 8).swapaxes(1, 2).reshape(-1, 4)
            data += bytes((tiles << [0, 2, 4, 6]).sum(1).astype(np.uint8))
    return struct.pack(f"<I{len(oam)}IHBBI", len(oam) // 2, *oam, len(data), 2, 4, 0) + data


def block(at):
    """The table for the address `at` and the pictures after it: (clock value it lasts until, picture or 0) each."""
    entries, end = [], 0
    for start, stop, _, en in rows():
        if not end <= start < stop:
            raise ValueError(f"captions out of order at {start}")
        entries += [(start, None), (stop, picture(en))]
        end = stop
    entries.append((None, None))
    table, data = b"", b""
    for until, pic in entries:
        table += struct.pack("<II", 0xFFFFFFFF if until is None else round(until * TICKS),
                             at + 8 * len(entries) + len(data) if pic else 0)
        data += pic or b""
    return table + data


def colors():
    """The palette's first four colours, as the two words the routine writes."""
    c = [r >> 3 | g >> 3 << 5 | b >> 3 << 10 for r, g, b in COLORS]
    return c[0] | c[1] << 16, c[2] | c[3] << 16


def main():
    shots = [np.array([(148, 190, 140)] + COLORS[1:], np.uint8)[draw(en)] for *_, en in rows()]
    out = Image.new("RGB", (512, sum(-(-len(s) // 1) for s in shots) // 2 + 64), (148, 190, 140))
    x = y = 0
    for s in shots:
        if y + len(s) > out.height:
            x, y = 256, 0
        out.paste(Image.fromarray(s), (x, y))
        y += len(s)
    out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(sys.argv[1])
    print(len(block(0)), "bytes")


if __name__ == "__main__":
    main()
