# Story reviewer brief - Kumatanchi

You read one chapter of a JP->English fan translation of a Nintendo DS pet-raising comedy (2008) straight through, in
story order, the way a player meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (below, in this prompt)
- `docs/synopsis.md` (plot, who is who), `docs/style-reference.md` (voice per character), `glossary.md` (rulings at the
  top).
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging,
  up to its last line, `## END - N entries`; state N in your report. `[n]` is a line break, `%1` the player's name.
  Each scene is short and stands alone; lines a scene chooses between (by mood, friendship or trick) follow each other.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; a sentence split
  over several bubbles still reads as one; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Room
A suggestion must fit: a bubble holds 2 lines of about 28 letters (195 px), Sumomo's shop bubble 3 lines of about 17
letters (117 px), a title about 18 letters (130 px). Put `[n]` where the line breaks.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id - JP gist - problem - suggested EN`. Give the suggested EN in full, in backquotes.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
