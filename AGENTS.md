# Kumatanchi (Nintendo DS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `python tools/skill.py` prints its folder). Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Fresh clone: `git config core.hooksPath tools/hooks`; `pip install -r requirements.txt`; `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" desmume --version qa-5` (same for `xdelta3`, no version)
- Build:    `python -X utf8 tools/build.py`        -> build/kumatan-chi_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint, files in parallel; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kumatan-chi_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Setup:    `python -X utf8 tools/setup_check.py`  (build + skill doctor + guard + smoke)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kumatan-chi_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='menu'" --frames 900 --sheet` (names: `tools/debug/scenes.tsv`, or any script as `ev_rabi_a01`; never ask the user to play to a scene)
- Scenes:   `python -X utf8 "$(python tools/skill.py)/scripts/scene_states.py" regen tools/debug/scenes.tsv --rom build/kumatan-chi_en.nds --warp tools/debug/warp.lua --out work/states/scenes --jobs 6` (all states + proof shots); build, viewer and scenes in one: `python -X utf8 tools/debug_check.py`
- Boxes:    `python -X utf8 tools/box_check.py`  (marker build through all scenes: every text box holds its limit in `docs/boxes.tsv`; single lines: `tools/marker.py --set ID=TEXT`)
- Viewer:   `python -X utf8 tools/view.py --rom build/kumatan-chi_en.nds --out work/qa/view eve_rabi_a01:1-5 arm9:0208EE88` (any string in the game's own bubble, sign or item window; `--all furo` a whole family)
- QA:       `python -X utf8 tools/qa_check.py` (phase 8's gate: build, tour, reviews, coverage, centring; `--todo` lists the sheets to review); `tools/tour.py [NAME..]` plays scenes and the flows of `tools/debug/flows.tsv` into `work/qa/tour/`
- Text:     `python -X utf8 tools/batches.py fix FILE.tsv` puts English into `script/` (id, tab, text; checked first); `tools/text_check.py` proves text, story review and pictures complete; `tools/insert_check.py` that plus all tests and `docs/polish.md`; `tools/review.py` runs reviews, `tools/findings.py` turns reports into fixes
- Pictures: `python -X utf8 tools/redraw.py work/gfx/redraw` (menus, wording in `gfx/labels.tsv`), `tools/signs.py` (scenery), `tools/textures.py`, `tools/captions.py` (movie, `gfx/captions.tsv`); the build runs them all
- Events:   `python -X utf8 tools/play_events.py [NAME|FAMILY..]` (plays all 422 event scripts to their end; `--shots` keeps a picture of every line)
- Human QA: `python -X utf8 "$(python tools/skill.py)/scripts/humanqa.py" serve --orca --rom build/kumatan-chi_en.nds --strings work/qa/strings.tsv --play-arg=--strings=work/qa/strings.tsv --play-arg=--hook=tools/debug/playlog.lua --play-arg=--text-convert=tools/textcov.py:convert` (background task; the user plays and presses Page Down on problems; `humanqa.py watch` prints the reports)
- Release:  `python -X utf8 tools/release.py --version X.Y` (every gate, patch, re-apply, audit, `release/*.zip` with `docs/patch/README.md`; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Kumatan Chi (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/desmume/` (DeSmuME QA fork `qa-5`, https://github.com/mtlgames/desmume/releases/tag/qa-5; gitignored; default settings work). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (JSON, `jp` beside `en`; ids, `[n]` and speakers: docstring of `tools/script.py`; `python -X utf8 tools/script.py dump` refreshes it and keeps the English). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Skill gotchas: `docs/skill-gotchas.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- Run independent slow jobs (tests, emulator runs) side by side; keep measuring scripts near a minute. Never drop a check to save time.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
