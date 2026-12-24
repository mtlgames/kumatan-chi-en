# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check is next (phase 6, translation, done 2026-12-24). The build is English throughout: text,
  menus, scenery signs, textures and the opening movie's credits.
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
  - Phase 6: all texts translated and reviewed: 45 batch reviews, then the story review of 12 chapters in three rounds. Its
    important points are fixed; the last wording of chapters 02, 10 and 11 (a few lines) had no further reading. The
    pictures are redrawn by the build (`tools/redraw.py`, `signs.py`, `textures.py`; survey: `docs/re/graphics.md`), the
    movie has captions (`tools/captions.py`). Proof of all of it: `tools/text_check.py`. An independent review found two
    important points, both fixed: 大 and 小 on the letter pages of the keyboard are A and a, and さる山 is Monkey Mountain
    everywhere.
- **Next, phase 7:**
  - `docs/polish.md`: 102 open minor notes from the story review and the review of phase 6. Tick each: done, or turned down
    and why. Fixes go in with `tools/batches.py fix`; afterwards make the chapters again (`tools/batches.py chapters`), run
    `qa_gate.py init` on them, then `tools/review.py story` on the changed ones and `qa_gate.py verdict` on each report
    into a new folder per round (`work/qa/story/verdicts/r5/NAME.tsv`; why: last line of `docs/skill-gotchas.md`), else `text_check.py` and the release fail. Never write a verdict by hand: the `fixed` of 02, 10 and 11 (`*_r3.tsv`)
    was, so give those three to the reviewer again in any case.
  - The name keyboard opens on the hiragana page; make it open on the letters (`docs/re/engine.md`).
  - `romdiff.py`: no writes outside the allowed ranges. A `check` for phase 7 in `docs/status.json`.
- **For later phases:**
  - Phase 8, not in the scene list yet: the two letter pages of the name keyboard (scene `name`, then touch 30,87 for `A/1`
    and 54,87 for `a`), the birthday and hand steps after the options, loading a save, the result screens of lesson and show. Look closely at the redrawn pictures: photo and touch mode labels (their legend of buttons, "Film",
    "Shutter Chance"), the shop and practice buttons in all sizes, the signs in all four times of day. On the options page the green cursor frames
    only the middle of "Bottom": the field is three cells wide now, the cursor still one.
- **Speed:** other projects' emulators share this machine, ten at a time; `emu.py` then waits for a free place (its log says
  so). `box_check.py` takes about a minute when it is idle, over twenty when it is full; that is no hang.
  Now and then an emulator crashes while closing (exit 3221226505, its log already says `SCENE_OK`): run that scene again.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops the work. Some names in the credits have no known reading in Latin letters;
  these are guesses, to be corrected in `script/arm9/credits.json` and `gfx/captions.tsv` if anyone knows better: 留桜良姫
  "Raki Ruo", 紫季伊冬那 "Itona Shiki", 坂上なち "Nachi Sakagami", 菅野拾弐 "Juni Kanno", ボマーン "Bomaan",
  スタジオバスマウス "Studio Bus Mouse", セルダンデザイン "Seldan Design".
