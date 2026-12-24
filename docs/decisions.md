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
