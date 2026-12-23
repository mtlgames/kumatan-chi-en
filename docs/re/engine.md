# Code, font and memory

arm9 loads at 0x02000000, entry 0x02000800, 753,720 bytes, not compressed; no overlays. ARM code, not Thumb.
`tools/unpack.py` then `tools/arm9dis.py` write a listing to `work/arm9.asm`. "Read" below means read in that listing.

## The message window (read; one class draws all text)

The font functions are called from this class only (`tools/arm9dis.py --calls 2037984`, `20379cc`), so a change here
reaches every message, menu and bubble. Vtable 0x02093FD4, constructor 0x02027F90.

| Address | What |
|---|---|
| 02028128 | open(this, text, mode): copies the text with strcpy to `this+0x70` |
| 02028204 | update: opens the box, types the text out, waits, closes |
| 020285E0-0202871C | takes the next character: high bit set = 2 bytes, else **1 byte** |
| 02028A74 | measures the text (width, height) |
| 02028938 | picks one of the ready-made box sizes from width and line count |
| 02028D88 | draws one character; `0A` starts a new line; `20` and `8140` draw nothing |
| 02037984 / 020379CC | NitroSDK font calls: character to glyph, glyph to widths |

What this means for English:
- **The text buffer is 100 bytes** (`this+0x70` to `this+0xD4`), and strcpy does not check. The longest original
  string fits; an English one can overflow into the next fields. Enlarge or move the buffer, or lint the length.
- One-byte characters already work in the reader, so plain ASCII is possible once the font has those glyphs.
- **Fixed advance:** every character moves the pen by the font's default width + 1 (13 px) and is centred in its cell
  by its own width. Proportional English needs two changes: the pen step at 02028E94 (add the glyph's own width) with
  the centring at 02028E38, and the same sum in the measuring loop at 02028B44.
- Box sizes come from a short list (6 widths x 2 heights and special shop and show boxes), as sprites. Wider text
  means a bigger ready-made box, up to about 15 full-width characters (195 px).

## Fonts

| File | Cell | Glyphs | Notes |
|---|---|---|---|
| `kumafont.nftr` | 12x12, 1 bpp | 1055 | Shift-JIS; loaded at 02027990. Has full-width A-Z, a-z, 0-9 and symbols, **no one-byte codes** |
| `kumafont_e.nftr` | 7x14, 1 bpp | 93 | ASCII 20-7E. No reference to the name in arm9, so probably unused (**guess**) |

Both hold real per-glyph widths. `tools/nftr.py` reads them (**verified**: glyph sheets match the characters).
The font holds only the kanji the game uses, so it cannot show others.

## Memory and free space

- Static arm9 ends at 0x020B6E80; its BSS ends at 0x0218E720, which is also where the heap (arena low) starts. That
  value is stored at 0x02000BB0 (module params) and 0x02005648 (`OS_GetInitArenaLo`). **Read.**
- Autoload blocks: ITCM 0x01FF8000 (0x1140 bytes), DTCM 0x027E0000 (0x60 + BSS 0x4A0).
- Plan for longer arm9 text and hooks: a new autoload block at 0x0218E720, with both arena values raised past it, and
  the string pointers repointed (platform-nds.md). Scripts and graphics are separate files and can simply grow; how
  much memory the script loader has is still to be tested (phase 5).
- Zero runs inside arm9: 0x02089FF4 (0x3B4), 0x0208CD6C (0x244), untested; 0x02096248 is in use (see text.md).
- ROM: 64 MB image, used up to 0x029B5824, so about 24 MB are free for files.
