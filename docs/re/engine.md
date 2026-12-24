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

In the original:
- The text buffer is 100 bytes (`this+0x70` to `this+0xD4`), and strcpy does not check.
- Every character moves the pen by the font's default width + 1 (13 px) and is centred in its cell by its own width.
- Box sizes come from a short list (6 widths x 2 heights and special shop and show boxes), as sprites.
- `%1` becomes the player's name (02027BD4): only the first one of a text, through a 256-byte buffer on the stack. The
  name has 6 characters at most, 12 bytes.
- The 7 windows (index at `this+0x64`): 0-2 have speech bubbles, 3-6 are plain fields.

## The English engine (`tools/engine.py`; **verified** by `tools/box_check.py`)

Every real build has it; the identity tests build without it. The `HOOKS` list names each changed instruction.

- **Proportional letters:** one-byte codes and the full-width digits and letters move the pen by their own width + 1.
  Other characters keep 13 px, so Japanese text looks as before. `—…é♥♪■×○` have one-byte codes 0E-15 (`CODES`;
  `■` is a paw), and 01-06 are blanks of 1-32 px, used to centre lines.
- **Text buffers:** 256 bytes for each window at 0x0218E800, outside the object. `script.misfits()` checks the length.
- **New memory block** at 0x0218E720, an autoload block of arm9: buffers, code, and the strings that outgrew their slot.
  The heap starts after it. With every text at full width it takes about 0x30000 bytes and all scenes still run.
- **Lists:** a row held 20 bytes of text. Now a row holds a marker byte (17) and the text's address.
- **Pixels instead of bytes:** the shouts of the audience, the news line and all centred windows go by the measured width.
- **One-character fields** (drama screen, sex) are three cells wide, for "Top" or "Boy".
- **Typing** shows 2 characters every 3 frames, not 1, as English lines have more characters.
- **Movie captions:** a hook in the movie player's loop (0x020445D0) shows English credits on the bottom screen as sprites
  120-127, by the movie's clock; the game's own front sprites go one priority back for it, as the board in the extras is
  made of sprites. Text, times and pictures: `tools/captions.py`; the player: graphics.md, Opening movie.
- **Default name:** `Keeper` (しいくいん has 5 characters, and the code pushed exactly 5).

Box limits in pixels and lines: `docs/boxes.tsv`; which text goes in which box: `tools/script.py` (`BOX_OF_*`). The
limits come from the original too: all its texts fit them but one name that the original cuts off (arm9:02094D08).

- **Name keyboard:** opens on the capital letters, the cursor on A. The object made at 0x02057FC4 holds the page at +68
  (0 kana, 1 letters), the page's second form at +6C (katakana) and +70 (small letters), the cursor's column and row at
  +95 and +96. Keys: table at 0x0208A558, 0x348 bytes a page, 0xA8 a row, 12 a key.
- **Name field and birthday:** the original counts 13 px a character. The hook `name_cursor` at 0x02057E30 puts the cursor
  under the letter by the real widths; `number_field` (0x0205A3E8 month, 0x0205A420 day) puts blanks before one or two
  digits, so both stand in the middle.
- **Buttons of a popup:** its object holds the number of its buttons at +0xC0 and their pictures at +0x88 and +0x8C, as
  numbers in the order of `gfx/labels.tsv` (4 Back, 6 OK, 21 Yes, 22 No). The original closed two statements with はい; both
  have OK now (0x0205E060, 0x02061E54).
- **Narrow pairs:** `KERN` puts one blank pixel into "I-", "-I" and "'!"; `APART` moves ♪ two pixels and ○ one to the
  right; 0 and 1 are our own glyphs (`fonts/signs.txt`), as the font's 0 is its O and its 1 has no room behind it.
- **Numbers in menus** are sprites, one a character: string at 0x020510A0, laid out by 0x02050F98 (alignment at +0x1C:
  1 centre, 2 right). "E" stands for the YEN sprite (cell 119), 円 in the original. The hook `sign_width` at 0x02051000
  gives it 15 px instead of 8, so a price stays in its field.
- **Options cursor:** the widget's +0x78 is the size of the frame, +0x80 its x. Size 2 at x 34 frames "Bottom".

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
- Scripts and graphics are separate files and can simply grow. **Verified** for scripts: with every line at full width
  the event scenes run. For arm9 text and code see The English engine.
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
- There are two random generators: xorshift 0x020406A4 (state 0x0218E1EC) and the C library's `rand` 0x02010DD0 (state
  0x0208E9C4), which her walks use. `rand` is seeded at boot (0x0202ED88) from console values that include the clock. The
  warp sets both, else a scene goes a different way depending on the second it starts in.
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

A window can be filled again from Lua (`tools/debug/boxview.lua`): new bytes into its text buffer, +0xD4 (next character)
to 0, step back to 2. Its canvas (+0x60) is as high as the text it was opened with.

Scenery: object at Game+0x34, its +0x64 = time of day 0-3 (files a-d). An event names its scenery by an index into the
list of 10-byte names at 0x02078CFC, loaded by 0x020277B8; `tools/debug/daytime.lua` sets both.

News line (**read**, 0x02063644): lines 1-39; the next one at 0x0218E58C, the one shown at 0x0218E588, 240 frames each
(0x02184D04), chosen by the facts at 0x0218E5A8; asleep: 0x02184CC0. `tools/debug/news.lua` shows them all.

### The save (RAM 0x0218A284, 0x7EF8 bytes, `DP-KUMA`; a new one is made by 0x02040040)

| Offset | What |
|---|---|
| +0x10 | start time in seconds (clock: 0x0203E474) |
| +0x1C | money, u32 |
| +0x20 | money spent, u32: one gallery picture for each 2,000 yen, up to 21 |
| +0x28 | popularity, u16 |
| +0x2A | affection, u16; the status words change at 500, 400, 200, 100 |
| +0x2C | hunger, u16; at 480, 360, 240, 120 |
| +0x30 | mood, 0-6 |
| +0x35 | photos left, 24 in a new save |
| +0x3C | events seen, 0x35 bytes of bits |
| +0x7C | furniture, one byte a piece to about +0x91: its set (0-6 = the letters a-g of `obj_NNN`, 4 shabby, FF none). **Verified:** +0x83 toilet door (1 = the WC sign), +0x8A TV (0 = the red one); the order of the others is a guess |
| +0x92 | playthings in the playground, 2 bytes: NN of `athNN`, FF none (5 = the stuffed bear) |
| +0xAC | player's name |
| +0xBC | food and other used-up items, 0x1D counts |
| +0x578 | owned items, 0x24 bytes of bits |
| +0x59C | photos |
| +0x3F54 | the five registered tools, 0-0x18 |
| +0x3F60 | flags: 4 lesson due, 8 show due, 0x10 bath event (**read**), 0x80 ending seen (staff roll in the extras) |
