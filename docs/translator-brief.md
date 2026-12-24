# Translator brief - Kumatanchi (Nintendo DS, 2008)

You translate part of the Japanese script of Kumatanchi into English for a fan patch. It is a gentle comedy: the player
keeps Kumatan, a small bear girl, for two weeks at a zoo whose animals look like people. Most lines are short jokes.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents.
Read files in parts (Read with offset 1 and limit 200, then on): a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match these voices.
2. `docs/synopsis.md` - who is who and the running jokes.
3. `build/terms_<batch>.txt` - glossary rows this batch uses (the whole table with notes: `glossary.md`). They are binding.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. `[n]` is a line break, `%1` the player's name. Lines are in story order, one line per
text box: read the whole scene first (`eve_rabi_a01:3` = line 3 of scene rabi_a01; line 0 is its title). A sentence often
runs over several boxes: make them read in sequence. Lines of only dots are left out, they are silences.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. ASCII with straight quotes and `...`, plus only these signs: `— … é ♥ ♪ ■ × ○`.

## Fit
The limit is `<pixels>px x<lines>`, checked by pixels in the game's proportional font. Put the `[n]` breaks yourself, at a natural pause, lines of
about equal length.
- bubble 195px x2: about 28 letters a line. Aim for 24.
- shop 117px x3: about 17 letters a line. shout 156px x1: about 22 letters. title and row 130px x1: about 18 letters.
- description 182px x3: about 26 letters a line.
- No blanks at the start or end: the build centres. `%1` is any name up to 78px.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK. If a glossary
row does not fit the sense of a line (the word means something else there), rephrase so that both work; if that is
impossible, leave the line and report it.
Dry-run a line with `python -X utf8 tools/batches.py fit "text[n]more" --box bubble`.

## Style
- Natural English that a player would enjoy, faithful in meaning, joke and mood. Adapt wordplay so the joke still lands; add nothing,
  skip nothing. A one-word cry stays a one-word cry.
- Keep the speaker audible, with the devices of `docs/style-reference.md`.
- "kuma" only where Kumatan's Japanese has くま / クマ as a tic. Vary its place and mark, and don't end a longer sentence
  awkwardly just for it: where a run of boxes all have it, one of them may drop it.
- Never abbreviate a word to fit. If a line can't fit without losing meaning, keep the meaning short and report `LONG: id`.
- Honorifics stay: -san, -kun (`%1さん` -> `%1-san`). Kumatan's おねえさん as address -> "Big Sis".
- The player's sex is unknown: "you", or "they" for the keeper. No a/an right before `%1`.
- Titles (line 0, box title) are chapter names: short and catchy, capitals as in a book title.
- Repeated Japanese within a batch: the same English when it is the same situation; vary cries such as くま～ when the mood differs.
- Don't write "GET!", "nakama", "desu" or notes in brackets.

## Consistency
Never edit `glossary.md` or anything in `tools/`. For a recurring name or term that is not in the glossary, pick a form, use it
throughout, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
