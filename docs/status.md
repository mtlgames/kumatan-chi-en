# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** all done. Version 1.0 was published on 2026-12-25 (GitHub release `v1.0`), after a play session by the owner
  that filed no reports.
- **Next:** player reports (GitHub issues). `tools/clean.py --yes` removed `build/`, most of `work/` and
  `tools/xdelta3`: fetch xdelta3 again ("Fresh clone" in `AGENTS.md`) and run `tools/build.py` first. A play session needs
  `work/qa/strings.tsv`, which `tools/tour.py` writes. The owner's save of 2026-12-25: `work/saves/human-20261225.dsv`.
- **Done:**
  - Phase 0: repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts,
    boot route to the save-file screen, container identity test (`tests/test_build.py`).
  - Phase 1: notes in `docs/re/` (index: `docs/re/README.md`), checked by `tests/test_recon.py`. Event scripts decoded
    and round-tripped, arm9 strings and tables located, text window and font read, survey of all Japanese graphics.
  - Phase 2: `tools/debug/warp.lua` enters any scene or event script about 85 frames after power-on. `scenes.tsv` has 73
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
  - Phase 6: all texts translated and reviewed: 45 batch reviews, then the story review of 12 chapters. Every chapter has a
    reviewer's `ok` or `fixed` on its current text; 02, 10 and 11 were read again in full (`verdicts/r5`), all `ok`. The
    pictures are redrawn by the build (`tools/redraw.py`, `signs.py`, `textures.py`; survey: `docs/re/graphics.md`), the
    movie has captions (`tools/captions.py`). Proof of all of it: `tools/text_check.py`. An independent review found two
    important points, both fixed: 大 and 小 on the letter pages of the keyboard are A and a, and さる山 is Monkey Mountain
    everywhere.
  - Phase 7: every note in `docs/polish.md` is settled, and all 12 chapters were read again on the final text
    (`verdicts/r6` to `r8`). The name keyboard opens on the letters. `tests/test_writes.py` proves that the build writes only text,
    pointers, hooks, the font and the redrawn pictures, and leaves no Japanese where text is read. All in one:
    `tools/insert_check.py`.
  - Phase 8: `tools/tour.py` plays 139 scenes and flows (`scenes.tsv`, `flows.tsv`) on the build and on the original and
    shows every text in a window of its kind (`tools/view.py`): 549 sheets, each with a reviewer's `ok`, all 11,996 texts
    seen. Found and fixed: invisible labels in photo mode, a second 熊注意 sign, "Unable to Continue" cut off, letters
    left under the maker's logo, labels off centre, tight letters. One command for all of it: `tools/qa_check.py`.
  - Phase 9: `tools/release.py --version 1.0 --force` builds, runs every gate side by side, makes the patch, applies it to a
    clean dump, compares, checks it for original data and zips it with `docs/patch/README.md`. `tools/play_events.py` plays
    all 422 event scripts to their last line. Seven agent playtesters played every group of chapters; their 27 notes are
    fixed or ruled in `docs/bugs.md`, none was a crash or a blocker. Fixed for them: cursor of the name field, birthday
    fields, the note after a photo, OK instead of Yes under statements, two icon badges, some wordings.
- **What the checks do not cover:** nobody played the 14 real days in one run, the scenes were entered one by one; no real DS.
- **After any change of code, font, pictures or text:** `tools/qa_check.py --todo`, then `vqa.py` from the skill on
  `work/qa/chunks/` (verdicts into `work/qa/verdicts/`, brief `docs/visual-qa-brief.md`, `--batch 6 --jobs 6`, no `--jp`: the
  sheets hold both games), then `tools/qa_check.py`. A tour takes 10 to 20 minutes on a new build, 90 seconds on the same;
  sheets whose pixels did not change keep their verdict.
- **After any change of text:** put it in with `tools/batches.py fix`, then `tools/batches.py chapters`, `qa_gate.py init`
  on them, `tools/review.py story` on the changed ones and `qa_gate.py verdict` on each report, into a new folder per round
  (next: `work/qa/story/verdicts/r12/NAME.tsv`; why: `docs/skill-gotchas.md`), else `text_check.py` and the release fail.
  Never write a verdict by hand. Each round finds new matters of taste: fix what is wrong, turn the rest down with a reason.
- **A new version:** make the change and its reviews as above, then `tools/release.py --version 1.1`. `docs/text_unshown.tsv`
  is empty on purpose. Notes of taste from story rounds r9 to r11 that were turned down are in `work/qa/story/reports*/`;
  none is an error. A build at another path, for a try beside running emulators: `tools/build.py build/test.nds`.
- **Speed:** other projects' emulators share this machine, ten at a time; `emu.py` then waits for a free place (its log says
  so). `box_check.py` takes about a minute when it is idle, over twenty when it is full; that is no hang.
  Now and then an emulator crashes while closing (exit 3221226505, its log already says `SCENE_OK`): run that scene again.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops the work. Some names in the credits have no known reading in Latin letters;
  these are guesses, to be corrected in `script/arm9/credits.json` and `gfx/captions.tsv` if anyone knows better: 留桜良姫
  "Raki Ruo", 紫季伊冬那 "Itona Shiki", 坂上なち "Nachi Sakagami", 菅野拾弐 "Juni Kanno", ボマーン "Bomaan",
  スタジオバスマウス "Studio Bus Mouse", セルダンデザイン "Seldan Design".
