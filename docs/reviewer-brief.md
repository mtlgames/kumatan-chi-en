# Translation reviewer brief - Kumatanchi

You review one batch of a JP->English fan translation of a Nintendo DS pet-raising comedy (2008). Read-only: no edits, no
git, no subagents. The check tool already enforced ids, control codes, encoding, box width, glossary spellings and stub
lines: judge translation quality. Return the report as your final message; the controller saves it.

## Inputs (below, in this prompt)
- `glossary.md` (rulings at the top) and `docs/style-reference.md` (voice per speaker).
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, up to its last line,
  `## END - N entries`; state N in your report. `[n]` is a line break, `%1` the player's name.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what
  it means. Puns are allowed to change as long as the English is a joke that fits the scene.
- Consistency: glossary names exactly; honorific relationships stable within a scene.
- Jokes and wordplay that lost their punch; abbreviated names or terms; phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks (Kumatan's "kuma", ...), register and emotional intensity
  must come through, not be normalised into neutral prose.
- Naturalness: everyday spoken English, light comedy; no calques of Japanese phrasing.

## Room
A suggestion must fit: a bubble holds 2 lines of about 28 letters (195 px), Sumomo's shop bubble 3 lines of about 17
letters (117 px), an item description 3 lines of about 27 letters (182 px), a title or list row about 18 letters (130 px).
Put `[n]` where the line breaks. Don't report a line as Important only to polish its style: that is Minor.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each on one line: `id - JP gist - problem - suggested EN`. Give the suggested EN in full, ready to use, in backquotes.
### Assessment
Approved | Needs fixes - one sentence why.
