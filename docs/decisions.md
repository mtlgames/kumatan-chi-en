# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 are the owner's standing answers, given in the harness prompt.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first; not asked separately. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. Never run `gh release create` or change the repo's visibility; the work ends at a verified release zip. |
| D7 | 2026-12-23 | Review agent and existing saves | - | Reviews: `claude:claude-opus-5-6:high` through the skill's `review_agent.py`. No saves provided: build the debug tool as usual. |
| D8 | 2026-12-24 | Engine choices (agent default, D6) | one-byte proportional letters, half-width font | The game's own letters at their real width: about 30 letters a line instead of 15. Typing at twice the letters per step. Default player name `Keeper`. |
| D9 | 2026-12-24 | Voices (agent default, D6) | plain English for all, a manner of speaking each | One manner each, in `docs/style-reference.md`. Kumatan says "Kumatan", never "I", and keeps her "kuma" at the end of a line; Neko-kun "ya", Tora folksy, Ushi "moo" puns with a thug underneath, Sarujii an old countryman ("Aye"). |
| D10 | 2026-12-24 | Parody titles and puns (agent default, D6) | literal, a pun that works in English | A pun that works: ノラえもん Strayemon, どこまでいっしょ "Are We Bear Yet?". List: `glossary.md`. |
| D11 | 2026-12-24 | Title logo くまたんち (follows D5) | keep, "Kumatanchi" in the same style | Keep, as no official English logo exists; the same for its small copies on menus and in photo mode. An English one is drawn and off: `ENGLISH_LOGO` in `tools/textures.py`. |
| D12 | 2026-12-24 | Credits inside the opening movie (agent default, D6) | re-encode the video, cover them with sprites, captions on the other screen | English captions on the bottom screen, at the times of the Japanese ones. The video stays untouched: no loss of quality, and the patch does not carry it. |
| D13 | 2026-12-24 | Signs (agent default, D6) | - | かわや "WC", さるやま "MONKEYS", 熊注意 "BEARS!", みかん "ORANGES", 円 "YEN". Kept: 氷 on the shaved-ice flag, smudges nobody can read, the kana pages of the keyboard and the あ key that leads to them (大 and 小 on its letter pages are "A" and "a"), and "KUMA-TAN" under the portrait on the status screen: the game's own English lettering, though the text writes Kumatan. |
| D14 | 2026-12-24 | Name keyboard (agent default, D6) | hiragana first as in the original, letters first | Opens on the capital letters with the cursor on A. The kana pages stay one touch away. |
| D15 | 2026-12-24 | Visual QA (agent default, D6) | - | Not defects: "Neko-tan" beside "Neko-kun" (the original changes too), "By the sheashore" (the tongue twister goes wrong), "What kind of bear... is still just a bear" (a riddle), lower case where a bubble goes on with a sentence. Changed: ♪ stands two pixels off the letter before it, "I-I" and "'!" get a pixel between them, 0 is narrower than O, 1 has room behind it, YEN stays in its field, yes/no questions have two lines like the original's, the photo counter says "Film 24 left". |
| D16 | 2026-12-24 | English the game drew itself (agent default, D6) | keep all of it, change what misleads | The badges ATHLETIC and REFORM on the icons of the lists are "PLAY" and "REMODEL" now, as the buttons beside them say Playthings and Remodel. INTERIOR, ITEM, FOOD, PHOTO, DRAMA, ACTION and DATA stay. |
| D17 | 2026-12-25 | Publishing 1.0 | - | The owner played the build, said "all good" and asked to publish: repository public, release `v1.0`. This covers 1.0 only; D6 still holds for later versions. |
