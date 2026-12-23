# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **read** - seen in the disassembly, not yet tried in the emulator.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are for the dump in `rom.sha1`. `tests/test_recon.py` checks the main facts on every commit.

| File | Covers | State |
|---|---|---|
| [text.md](text.md) | encoding, event scripts (`.kds`), strings and pointers in arm9, banner | verified; some script commands guessed |
| [engine.md](engine.md) | the text window, font, memory, free space, main states and screens, the save | scenes verified; window code read |
| [graphics.md](graphics.md) | file formats, survey of Japanese drawn as graphics, opening movie | formats verified, survey complete for the files |

Earlier work: none found (2026-12-23: no English patch or tools for this game in a web search; Data Crystal lists it only as a
translation request).

Codecs (`X(data)`, edit, `.save()`; `tools/parts.py` maps file types to them, `build.py` runs every part through its own):
`kds.py` scripts, `arm9text.py` arm9 strings, `nftr.py` font, `nitro.py` graphics and banner. `script.py` moves the texts
between the ROM and `script/`.

Tools: `tools/unpack.py` (files and arm9 to `work/unpacked/`), `gfx.py` (draws every graphic),
`arm9dis.py` (listing, callers), `events.py` (event id to script), `view.py` (any string in the game's bubble),
`tools/debug/trace.lua` (logs states, steps and screens during any emulator run).
