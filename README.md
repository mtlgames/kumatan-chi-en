# Kumatanchi English translation

Unofficial English fan translation of **Kumatanchi** (くまたんち, Nintendo DS, Vanillaware / Dimple, 2008): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story: all 422 scenes, prologue and endings | Translated |
| Menus, items, shop, tutorials, news, practice and shows | Translated |
| Buttons, banners and signs drawn as pictures | Translated (redrawn) |
| Name entry | Translated; opens on the English letters |
| Credits, in the staff roll and in the opening movie | Translated (the movie's as captions on the lower screen) |
| Title logo くまたんち | Left in Japanese: there is no official English logo |
| Voices and songs | Left in Japanese (sound) |

Known issues: the readings of a few names in the credits are guesses. Tested in DeSmuME from a cold boot, not on a real DS; the
14 days of the game were played scene by scene, not in one run.
Progress and open points: `docs/status.md`.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/kumatan-chi-en
cd kumatan-chi-en
pip install -r requirements.txt
# copy your dump to: rom/Kumatan Chi (Japan).nds
#   (67,108,864 bytes, CRC32 33009B55, MD5 4d4acc0d01451f565d54caa27f8bbf67,
#   SHA-1 e4679dafc91bd33bd9fd00fec410d041c3f50b9c; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/kumatan-chi_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Vanillaware's and Dimple's and is
included only so the translation can be checked against it. Kumatanchi is (c) 2008 Vanillaware / Dimple; this project is
not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
