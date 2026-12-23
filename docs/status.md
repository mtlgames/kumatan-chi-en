# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next (phase 1, recon, done 2026-12-23). Last build: byte-identical to the original.
- **Done:**
  - Phase 0: repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts,
    boot route to the save-file screen, container identity test (`tests/test_build.py`).
  - Phase 1: notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`. Event scripts decoded
    and round-tripped, arm9 strings and tables located, text window and font read, survey of all Japanese graphics.
- **Size of the job:** 7016 script strings and about 4960 in arm9 (127,000 characters), about 30 groups of graphics text.
- **Next, phase 2:**
  - Find how a script is started by name (file names in arm9, e.g. `eve_sumo_c01.kds` at 0x020B5C14) and the game's main
    scene switch; build `tools/debug/warp.lua` and `scenes.tsv`. `tools/unpack.py`, then `tools/arm9dis.py`, give a listing.
  - New game stops at name entry (touch 決定); a held A button does not pass it. Birthday, sex and hand follow.
  - Look at the hot spring comment (op `16` in `eve_furo_*`) and the staff roll while there.
- **For later phases:**
  - The text window copies each string into a 100-byte buffer without checking, and moves 13 px per character: both
    need a patch for English (phase 5, `docs/re/engine.md`).
  - The opening movie has Japanese captions inside the video (phase 6, `docs/re/graphics.md`).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
