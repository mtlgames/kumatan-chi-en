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
- Zero runs inside arm9: 0x02089FF4 (0x3B4) holds the debug warp's code and texts (`tools/debug/`), and every scene
  still runs, so it is free (**verified**; keep a patch out of it or move the warp). 0x0208CD6C (0x244) is untested;
  0x02096248 is in use (see text.md).
- The ITCM code (0x01FF8000) is stored in arm9 at 0x020B6E80; `tools/arm9dis.py` shows it for 0x01FFxxxx addresses.
- ROM: 64 MB image, used up to 0x029B5824, so about 24 MB are free for files.

## Scenes (**verified** in the emulator by `tools/debug_check.py`, unless marked)

`Game = *0x02184F28` (in DTCM). Game+0x48 = event script player, +0x58 = the **scene task**, which runs the whole game:

| Offset in the scene task | What |
|---|---|
| +0x4C | main state (table below) |
| +0x4D, +0x4E, +0x4F | steps inside the state; written by `setStep` 0x01FF8AF4 |
| +0xB0 / +0xB4 | event id to play in state 9 / state before |

`changeScene(task, state)` is 0x02046634, the dispatcher 0x02044B9C.

| State | Scene |
|---|---|
| 0, 1 | boot |
| 2 | logos, title, opening movie |
| 3 | file screen |
| 4 | new game: name, sex and birthday, options, then prologue events 379-381 |
| 5 | main menu over the zoo map: save, album, shop, lesson, touch |
| 6 | touch mode: hand, camera, ITEM, exit |
| 7 | items |
| 8 | shop: buy, sell photos, talk, tutorials |
| 9 | event script |
| 10 | save |
| 11 | register tools for a lesson or show |
| 12, 13 | lesson, show |
| 14 | photo album |
| 15 | extras: films, dramas, gallery |
| 16 | ending: staff roll from popularity 5000, else a save screen (**read**) |

- Tasks form a tree (first child +0x24, next sibling +0x30). The first word is the vtable, constant in arm9, so it says
  which screen is open; heap addresses move between builds. The classes in use are named in `tools/debug/scenes.lua`.
- States 12 and 13 lack Kumatan when entered directly. Enter state 5 with tools at save+0x3F54 and flag 4 (lesson) or
  8 (show) at save+0x3F60: she walks off and the lesson opens about 1400 frames later.
- The Kumatan object is at `*0x0218E2A0`; its +0x7C = 1 plays the scene where she wakes up, about 1500 frames
  without input. The warp sets 0.
- The ending starts when 14 days have passed since the start time (save+0x10, seconds) and flags 0x20 (ending begun) and
  0x80 (ending seen) are clear, on the way back to state 5 (0x02047750). 0x02053310 picks the script: popularity 5000 or more `epil_a01`, later (flag 0x40)
  `a02`; below that `a03`, later `a04`.
- Event ids: 0x02087CF4 (family names) and 0x02087D28 (first id of each letter), 422 ids, one per script
  (`tools/events.py`).
- When an event may play: 0x0205289C reads its record at 0x02087F64 + 0x16 x id: event that must come first (u16), day
  (u8 at +2), then ranges for save +0x24, popularity and +0x2E, and a minimum for +0x26 (**read**). From day 14 none
  plays until the ending has been seen. 0x02053260 picks the shop talk, 0x02053098 the bath event.

Script player: +0x4C/+0x4D step (2.3 waits on a command, 2.4 next), +0x60 the loaded script, +0x6C next command, +0x70
next string. Script: +0x9C commands, +0xA0 table of string pointers. The message window's step (+0x4D) is 2 opening,
3 typing, 4 waiting for a press, 5 closing. A text equal to the one on screen is skipped (0x02027BB8).

### The save (RAM 0x0218A284, 0x7EF8 bytes, `DP-KUMA`; a new one is made by 0x02040040)

| Offset | What |
|---|---|
| +0x10 | start time in seconds (clock: 0x0203E474) |
| +0x1C | money, u32 |
| +0x20 | money spent, u32: one gallery picture for each 2,000 yen, up to 21 |
| +0x28 | popularity, u16 |
| +0x35 | photos left, 24 in a new save |
| +0x3C | events seen, 0x35 bytes of bits |
| +0xAC | player's name |
| +0xBC | food and other used-up items, 0x1D counts |
| +0x578 | owned items, 0x24 bytes of bits |
| +0x59C | photos |
| +0x3F54 | the five registered tools, 0-0x18 |
| +0x3F60 | flags: 4 lesson due, 8 show due, 0x10 bath event (**read**), 0x80 ending seen (staff roll in the extras) |
