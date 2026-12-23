# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build is next (phase 4, extract, done 2026-12-24). Last build: byte-identical to
  the original, since no text is in English yet.
- **Done:**
  - Phase 0: repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts,
    boot route to the save-file screen, container identity test (`tests/test_build.py`).
  - Phase 1: notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`. Event scripts decoded
    and round-tripped, arm9 strings and tables located, text window and font read, survey of all Japanese graphics.
  - Phase 2: `tools/debug/warp.lua` enters any scene or event script about 85 frames after power-on. `scenes.tsv` has 67
    scenes with states and proof shots in `work/states/scenes/`; `tools/view.py` shows any string in the game's bubble.
    One command for all: `tools/debug_check.py`. States, screens and the save are described in `docs/re/engine.md`.
  - Phase 3: `tools/build.py` decodes and rewrites every part it can edit (scripts, arm9 strings, fonts, tiles, palettes,
    screens, cells, textures, banner; list in `tools/parts.py`). With no edits the image is identical; `build(orig, edit)`
    is the hook for changing parts, and a test proves that edits land and nothing else moves.
  - Phase 4: all 11,997 texts are in `script/` with speaker and kind (`tools/script.py`), and the build puts every filled
    `en` into the ROM. `tests/test_script.py` proves the round trip and searches the ROM for Japanese without an entry:
    none but two digit and blank strings (`docs/re/text.md` §Traps).
- **Size of the job:** 7016 script strings, 4980 in arm9 and the DS menu title (about 8340 different texts, 127,000
  characters), about 30 groups of graphics text.
- **Next, phase 5:** the engine work below, then a marker build with each entry's id as its English
  (`script.editor(docs)` takes any documents), box sizes measured per text group, and `box`/`max` fields in `script/`
  (`script.py dump` keeps added fields).
  - `arm9text.py` only writes a string into its own slot; longer English needs the new memory block of
    `docs/re/engine.md` §Memory. `tools/view.py arm9:...` reads the string at its old address: make it follow the pointer
    once strings move.
  - The text window copies each string into a 100-byte buffer without checking, and moves 13 px per character: both
    need a patch for English (`docs/re/engine.md`).
  - The warp's code sits in the zero run at 0x02089FF4, and it checks a few arm9 code words before patching. Keep patches
    out of both, or move the warp.
  - The warp's save has no player name, so `%1` in a text shows nothing. Poke save+0xAC to test long names.
- **For later phases:**
  - `tools/batches.py` still has the skill's sample ADAPTER: set `NEWLINE = "[n]"` and `%1` as a code (phase 6).
  - The opening movie has Japanese captions inside the video (phase 6, `docs/re/graphics.md`).
  - Not in the scene list yet, to add when their text is checked (phase 8): the birthday and hand steps after the
    options, loading a save, selling a photo, an opened album photo, the result screens of lesson and show.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
