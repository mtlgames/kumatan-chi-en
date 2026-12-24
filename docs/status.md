# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate is next (phase 5, engine and marker build, done 2026-12-24). No text is in English yet: the build
  is the Japanese text on the English engine.
- **Done:**
  - Phase 0: repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts,
    boot route to the save-file screen, container identity test (`tests/test_build.py`).
  - Phase 1: notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`. Event scripts decoded
    and round-tripped, arm9 strings and tables located, text window and font read, survey of all Japanese graphics.
  - Phase 2: `tools/debug/warp.lua` enters any scene or event script about 85 frames after power-on. `scenes.tsv` has 71
    scenes with states and proof shots in `work/states/scenes/`; `tools/view.py` shows any string in the game's bubble.
    One command for all: `tools/debug_check.py`. States, screens and the save are described in `docs/re/engine.md`.
    The warp fixes both of the game's random generators, so a scene goes the same way at any time of day.
  - Phase 3: `tools/build.py` decodes and rewrites every part it can edit (scripts, arm9 strings, fonts, tiles, palettes,
    screens, cells, textures, banner; list in `tools/parts.py`). With no edits the image is identical; `build(orig, edit)`
    is the hook for changing parts, and a test proves that edits land and nothing else moves.
  - Phase 4: all 11,997 texts are in `script/` with speaker and kind (`tools/script.py`), and the build puts every filled
    `en` into the ROM. `tests/test_script.py` proves the round trip and searches the ROM for Japanese without an entry:
    none but two digit and blank strings (`docs/re/text.md` §Traps).
  - Phase 5: the English engine (`tools/engine.py`, `docs/re/engine.md` §The English engine): proportional letters, 256-byte
    text buffers, room for longer arm9 text, faster typing, default name Keeper. Every entry in `script/` names its `box`;
    `docs/boxes.tsv` has the limits, measured in the game by `tools/box_check.py` (marker build, all scenes, one shot of
    each box in `work/qa/shots/`). `tools/marker.py` makes test builds, `--set ID=TEXT` tries single lines.
- **Size of the job:** 7016 script strings, 4980 in arm9 and the DS menu title (about 8340 different texts, 127,000
  characters), about 30 groups of graphics text.
- **Next, phase 6:**
  - `tools/batches.py` still has the skill's sample ADAPTER: set `NEWLINE = "[n]"`, `%1` and `%s` as codes, and use
    `script.misfits(docs)` for the fit (pixels, lines, bytes; `docs/boxes.tsv`).
  - Rules for the translators' brief: most bubbles take 2 lines of 195 px (about 28 letters), Sumomo's in the shop 3 of 117,
    a list row 130 px (about 18 letters). No blanks to centre a text: the build does it. Allowed signs beyond ASCII:
    `— … é ♥ ♪ ■ × ○` (`■` draws a paw); `[` and `]` only in `[n]`. At most one `%1` in a text; it counts as 78 px.
  - Entries of `kind` "piece" are joined with a number or name in the game (news line, photo price); "not text" ones stay
    as they are. Credits: each text is two lines of the roll and keeps its closing `[n]`.
  - The opening movie has Japanese captions inside the video (`docs/re/graphics.md`).
- **For later phases:**
  - Phase 7: the name keyboard opens on the hiragana page; make it open on the letters (`docs/re/engine.md`).
  - Phase 8, not in the scene list yet: the birthday and hand steps after the options, loading a save, the result screens
    of lesson and show.
- **Speed:** other projects' emulators share this machine. `box_check.py` takes about a minute when it is idle, up to six
  when it is busy; that is no hang.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
