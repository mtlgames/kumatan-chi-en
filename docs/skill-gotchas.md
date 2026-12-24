# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md §Step 0: the template's `docs/status.json` check for phase 0 needs nested quotes (doctor's `--smoke`); a small `tools/setup_check.py` that builds, then runs doctor and `emu.py --smoke` side by side, avoids them and is faster.
- pipeline.md §Recon: a 4 KB run of zeros in arm9 was a pool of empty strings, one per 4 bytes, with 1056 pointers into it. Count pointers into a zero run before calling it free.
- graphics.md §Find the source: 512x384 NDS pictures can come as three NSCR strips over one 4bpp NCGR, each strip counting tiles from its own 0x8000-byte bank; drawn from one base they look right but with scrambled colours.
- graphics.md §Survey: the opening movie (Mobiclip `.mods`) had credits inside the video; a static file sweep misses them, so also let the title screen idle.
- platform-nds.md §Emulator: on Windows the first DeSmuME boot of a freshly written 64 MB ROM took 23 s against 6-10 s for an existing file (probably the virus scan). Skip the write when the built image hasn't changed.
- emulator-qa.md §Debug tool: DeSmuME's JIT misses Lua exec hooks (one at the scene switch never fired). A warp needs none: on frame 1, before the game's code has run, write a small stub into free space and patch one call in RAM to it.
- emulator-qa.md §Debug tool: C++ games keep scenes on the heap, so a fixed RAM byte is a bad proof flag. Let the warp check the live objects (vtable addresses are constant) and write the result to one byte of its own.
- emulator-qa.md §Debug tool: forcing a scene from another one left its objects behind and crashed DeSmuME (exit 139). Enter from the title, where the game itself changes scene.
- emulator-qa.md §Debug tool: some objects (Game, on NDS) are in DTCM at 0x027E0000; a pointer check that accepts only main RAM rejects them.
- pipeline.md §Identity: `assert new == orig` on a 64 MB image makes pytest spend half a minute printing the difference; compare first, then assert the bool, and test each part on its own to name the broken one.
- pipeline.md §Identity: an identity test also passes when the build ignores its parts; add a test that edits one part of each kind and checks that only those bytes change.
- emulator-qa.md §String viewer: overwrite a loaded script's commands with a loop of "say" and point its strings at buffers refilled from Lua; about 40 frames a string, no hooks.
- pipeline.md §Extract: "a string follows a zero byte" is a wrong filter: 8 real labels came right after a pointer table or a number. Judge the bytes of the string itself, and refuse one-byte codes from 80 up (`FF FF FF FF` decodes as cp932).
- pipeline.md §Extract: a good coverage test asks whether every two-byte character of a candidate has a glyph in the game's own font. It told text from numbers and code with almost no exceptions.
- pipeline.md §Extract: C++ compilers scatter string literals, so dump in the order of the pointer tables, not of the addresses; names then sit beside their descriptions and joined pieces in reading order.
- pipeline.md §Checks: pytest prints every fixture of a failing test, 15 s for an ndspy ROM object; run with `--tb=short`.
- pipeline.md §Width gate: calibrate the box table on the Japanese first: all 11,991 originals fitted ours but one name the game itself cuts off, which proved limits and box assignment at once.
- pipeline.md §Marker: log the text windows from RAM (text, width, lines, canvas) while the scenes run; comparing each marker with its box catches a wrong box assignment that a look at the sheets misses.
- pipeline.md §Marker: a font's stored step can be 1 px short of the ink (q touched the next letter). Test ink against step for every glyph.
- emulator-qa.md §Debug tool: fixing the game's random seed in the warp moved the actors: routes tuned before it missed their button. Fix the seed first, then time the routes.
- emulator-qa.md §Debug tool: a game can have two random generators. With only its own one fixed, a scene failed in some runs, by the second it started in; the C library's `rand` (search arm9 for 0x41C64E6D) was seeded from the clock at boot. Prove a seed fix with 10 runs spread over several seconds, comparing a per-frame trace.
- emulator-qa.md §Running: several projects on one machine made a 60 s scene run take 6 minutes. List the emulators with their command lines before calling it a hang, and never kill by name.
- translation.md §Batches: 11,997 texts held only 8,340 different ones. Drop repeats before splitting batches, fill them in afterwards, and apply a review fix to every text with the same Japanese and English, but look at the list: one ふぅ is a bored sigh, the next a happy one in the bath.
- translation.md §Batches: keep a scene whole in one batch, and give the translator the speaker of each line.
- translation.md §Glossary: the lint looks at one bubble at a time. When a sentence runs over two bubbles, the English word order may move the name into the other one: reword so that each bubble keeps its own term.
- translation.md §Review: `qa_gate.py verdict` turns "None. <a remark>" under Critical into an `issue`, though the reviewer's assessment says `ok`. Read the report before believing the verdict.
- graphics.md §Parallel redraws: label banks share tiles between cells and sizes. Take the text sprites out of all cells first, then hand out the freed tiles again; drawing in place breaks the other sizes.
- graphics.md §Survey: make the survey table a test: every file of a row marked Done must differ in the build, and no other picture may (`tests/test_redraw.py`).
- platform-nds.md §Video: credits inside a movie don't need a new encode. If the other screen holds a still picture, a hook in the player's loop can show captions there: the game stands still, so spare sprites, spare sprite memory and BIOS call 0x10 (1 or 2 to 4 bits a pixel) are enough.
- platform-nds.md §Formats: Vanillaware's FMBS cut-outs (`.mbs` beside `.ftx`): layout in `tools/mbs.py`.
- SKILL.md §Ground rules: `python - </dev/null` with a heredoc elsewhere opens the REPL and hangs on Windows; use `-c` or a file.
- emulator-qa.md §Running: `emu.py` waits silently for a free slot when other projects run ten emulators; its log says so. Look there before thinking the game hangs.
- emulator-qa.md §Running: `desmume-headless` can crash on closing (exit 3221226505, "script returned but is still running registered functions") after the scene passed; seen once in 71 scenes on a full machine. Run that scene again; `scene_states.py` has no option for one scene, so give it a list with one line.
- graphics.md §Survey: "every file of a Done row differs" passes when a file holds several labels and one is still Japanese (大 and 小 on a keyboard page). For a row with several labels, test each one's sprite, and list in the row what stays.
- translation.md §Glossary: give a term every kana spelling the script uses (サル山 / さる山), else the lint misses the other one.
- translation.md §Review: `qa_gate.py` dates a verdict file by path and content, so a second `ok` with the same words over the old file keeps the old date and reads as NO VERDICT. Write each round into its own folder under `verdicts/`.
