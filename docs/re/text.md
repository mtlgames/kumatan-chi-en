# Text

All text is Shift-JIS (cp932), ends with a NUL byte and breaks lines with `0A`. There is no compression, no
dictionary and no other control code. `%1` is the player's name (9 uses in the scripts). Several arm9 strings are
printf formats (`%04d/%2d/%2d`, `%d`).

There are two homes: the event scripts (`.kds`) and arm9. About 12,000 strings, 127,000 characters in all.

## Event scripts: `/data/*.kds` (422 files, 7016 strings, 74,587 characters)

**Verified** by `tests/test_recon.py`: every file round-trips through `tools/kds.py`, and the string counts match.

| Offset | Size | Meaning |
|---|---|---|
| 0x00 | 4 | `KDSB` |
| 0x04 | 4 | 0 |
| 0x08 | 4 | number of commands (n) |
| 0x0C | 4 | number of strings |
| 0x10 | 4 x n | commands |
| 0x10 + 4n | | the strings, back to back, no padding, no offsets |

A command is `who` (u8: high nibble = side or slot, low nibble = kind), `op` (u8), `value` (s16).

- The ops that take text are `09` (say), `0F` (say, mostly `・・・・・・`), `10` (narration, letter) and `16` (an
  alternative line). Each takes the **next** string: there is no index or pointer, so strings can change length freely
  but never in number or order. Verified by the counts: strings = text ops + 1, string 0 being the event title;
  `eve_sumo_*` files have no title (+ 0).
- `16` appears five times in each of the 36 `eve_furo_*` files (hot spring): five versions of the comment on
  Kumatan's popularity, from very good to bad. The game shows only the one that fits it (**read**).
- Other ops (**guesses** from values): `01` end, `04`/`05` fade, `06` actor, `07` animation, `08`/`0B` walk to x,
  `0A` place at x, `0D` face left/right, `0E` music, `12` voice or sound id, `13` background, `14` time of day.
- Longest original line: 15 full-width characters. Lines per string: 4900 have one, 1892 two, 224 three (three only
  in the shop, `eve_sumo_*`).

File families: `prol` prologue, `epil` epilogue, `neko` `rabi` `saru` `tora` `ushi` one per friend, `magu` Maguro's
video letters, `furo` hot spring, `sumo_a` shop small talk, `sumo_b` shop events, `sumo_c` tutorials.

## arm9 strings (4978 strings, 55,863 characters)

Plain NUL-terminated strings, 4-byte aligned, zero padded, in 0x0208CFB0-0x020B6E80. **Verified:** each has a pointer
word (none is reached only by offset); found by scanning every aligned string that decodes as cp932.
`tools/arm9text.py` lists them with their pointers and writes them back in place (`tests/test_build.py`); a text that
is too long for its slot is an error until phase 5 adds room elsewhere. It skips strings that are only ASCII.

| Strings | Pointers | What |
|---|---|---|
| 0208CFB0-0208DFFC (68) | literals in code (02045628-02067E18) | system messages: save, delete, buy, sell, name entry; padded with `　` to centre |
| 0208EE88-020936C8 (566) | table 020753C8-02078028 | shop items, furniture, clothes: name and description |
| 02094718-02094D08 (86) | table 02094D20-02094E68, literals at 0203DF1C | names of the tricks (okeiko) |
| 020952A8-02096230 (226) | table 020878C4-02087CEC | what the show's audience shouts |
| 020972CC-020A63BC (2384) | tables 020A7DE0-020ACB68 (six pieces) | Kumatan's thoughts in her room |
| 020ACF50-020AE5AC (307) | tables 020AD08C-020AD0EC, 020AE628-020AEAA8 | menu labels, event titles, chapter names, gallery artists |
| 020AEAC4-020B42F8 (1089) | table 0208ABEC-0208C534, a few literals | friends' comments on the lessons |
| 020B4330-020B5578 (129) | tables 020B43E0-020B463C, 0208C5B8-0208C610, literals | furniture types, news ticker of the show |
| 020B59B0-020B6A9C (89) | tables 0208C5C0-0208C664, 020B6B28-020B6C98 | show titles, staff roll |

Traps:
- Strings share the area with file names (`gui_bg01.nscr`), printf formats and `KumaFont.NFTR`: keep those.
- 0x02096248 has 0x1084 zero bytes that look free. They are **not**: 1056 pointers lead into them (empty strings,
  one per 4 bytes).
- Many strings are repeated (`・・・・・・`, `やるぞ～！`), each with its own copy and pointer.
- The name entry screen says "at most 8 characters" (`最大８文字`): the name buffer limits English names too.

## Banner

The icon title in the DS menu (`くまたんち` / `ディンプル`), UTF-16 at 0x240 of the banner, six copies of 0x100 bytes.
Changing it needs new banner CRCs.
