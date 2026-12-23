# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next (phase 2, debug tool, done 2026-12-23). Last build: byte-identical to the original.
- **Done:**
  - Phase 0: repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts,
    boot route to the save-file screen, container identity test (`tests/test_build.py`).
  - Phase 1: notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`. Event scripts decoded
    and round-tripped, arm9 strings and tables located, text window and font read, survey of all Japanese graphics.
  - Phase 2: `tools/debug/warp.lua` enters any scene or event script about 85 frames after power-on. `scenes.tsv` has 67
    scenes with states and proof shots in `work/states/scenes/`; `tools/view.py` shows any string in the game's bubble.
    One command for all: `tools/debug_check.py`. States, screens and the save are described in `docs/re/engine.md`.
- **Size of the job:** 7016 script strings and about 4980 in arm9 (8341 different texts, 127,000 characters), about 30
  groups of graphics text.
- **Next, phase 3:** the container already repacks byte for byte (`tests/test_build.py`); phase 3 adds the parts: each
  `.kds`, the arm9 strings and the graphics formats the project will change.
- **For later phases:**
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
