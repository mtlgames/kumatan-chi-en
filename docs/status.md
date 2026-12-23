# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract is next (phase 3, identity build, done 2026-12-23). Last build: byte-identical to the original.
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
- **Size of the job:** 7016 script strings and 4978 in arm9 (8341 different texts, 127,000 characters), about 30
  groups of graphics text.
- **Next, phase 4:** write every text to `script/` from `kds.Kds` and `arm9text.Arm9Text` (plus the banner), read it back
  through `build()`'s `edit`, and test the round trip and the coverage. Then check the ASCII-only strings in arm9's text
  tables, which `arm9text.py` skips: a label in Latin letters may still need a change.
- **For later phases:**
  - `arm9text.py` only writes a string into its own slot; longer English needs the new memory block of
    `docs/re/engine.md` §Memory (phase 5).
  - The text window copies each string into a 100-byte buffer without checking, and moves 13 px per character: both
    need a patch for English (phase 5, `docs/re/engine.md`).
  - The warp's code sits in the zero run at 0x02089FF4, and it checks a few arm9 code words before patching. Keep patches
    out of both, or move the warp.
  - The opening movie has Japanese captions inside the video (phase 6, `docs/re/graphics.md`).
  - The warp's save has no player name, so `%1` in a text shows nothing. Poke save+0xAC to test long names (phase 5).
  - Not in the scene list yet, to add when their text is checked (phase 8): the birthday and hand steps after the
    options, loading a save, selling a photo, an opened album photo, the result screens of lesson and show.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
