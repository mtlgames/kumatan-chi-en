# Visual-QA reviewer brief - Kumatanchi

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything except
your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`. Names and terms: `glossary.md`.

## Judge
Two kinds of sheet:
- **Scenes and flows** (`shop_buy`, `flow_food_2`, `news_1`): up to 4 moments, two a row. A moment is a pair: left the English
  build, right the Japanese original at about the same time, each 256x384, the two screens of the DS one above the other
  (`flow_house_..`, `.._zoo_..`: only the bottom screen, doubled). People walk and texts differ in length, so the two
  need not match picture for picture. Japanese in the right one of a pair is no defect. Compare: a label the original
  has and the English lacks is one.
- **Texts** (`text/rabi_003`, `text/thoughts_012`): 30 texts of the script, each in a speech bubble, cut out and doubled
  (`.._sign`: on the hanging board, 24 a sheet; `.._description`: in an item's window). A viewer puts them there, so the
  speaker, the place and the size of the bubble mean nothing, and the cut may take the rim of a bubble but never of a
  letter. Judge the letters, the line breaks and whether the text stays inside the bubble. Neighbours in `items` or
  `system` do not belong together. Each different text is shown once, so a sentence may go on from a text that stands
  on another sheet; `%s` and `%1` are filled in by the game; half a sentence such as "I'll buy it for" is a piece the
  game joins; one text is empty on purpose.

An `issue` is any of:
- Japanese still visible (but see the list of what stays);
- text over the edge of its box, clipped, or running off the screen; a number or its unit over the edge of its field;
- text off centre where the original centres it: a button, a sign, a label, a cursor that frames only part of a word;
- garbage tiles, wrong or missing letters, a line or stray pixels across letters, letters that touch;
- a word split over two lines, or two words run together;
- an empty box where a text belongs, in a settled frame;
- a cursor or icon that covers a letter; text left over from the screen before; Japanese pixels beside English;
- a name that differs from `glossary.md`; a spelling mistake; English that makes no sense where it stands.

A defect that repeats is an `issue` on every sheet it shows on: "looks systematic" or "minor" is no reason for `ok`.

Not a defect, `ok`:
- a text still typing out (the rows of a list type side by side: then all stop after the same number of letters; "16 Takehito Harad" in
  `flow_picture_21` is caught scrolling by, its last letter follows within 20 frames), a page
  still turning (the pale page with the zigzag edge or the small logo), a window opening;
- a window closing: for one frame a speech bubble's text stands without its bubble, or a banner that has shrunk to a dot
  stands over windows already empty. The original does both, frame for frame, only the two sheets stop at other frames;
- the news line under the STATUS table without text: it is empty for a moment between any two lines, and the two builds
  are not at the same line. A speech bubble without text beside the TOUCH! sign is the same moment between two texts;
- another colour of the sky, the map or the light than the original's: it follows the console's clock;
- in `text/ticker_..`: a line that runs off the right edge. These belong in the wider news line, see the `news_` sheets;
- anything the original's sheet shows in the same way;
- what stays Japanese on purpose: the logo くまたんち on the title and in the corner of menus, the kana pages of the name
  keyboard and its あ key, the shaved-ice flag 氷 in a gallery picture, the credits inside the opening movie on the upper
  screen (English captions stand on the lower one), unreadable squiggles on books and labels;
- the game's own English art: STATUS, SHOPPING, INTERIOR, KUMA-TAN, NEKO... (its REFORM and ATHLETIC are REMODEL and PLAY in ours);
- the player's name WWWWWW or full-width WWWWWW: a test of the widest name; the money 999999 and days with other numbers;
- a banner such as "Placed!" that covers the text below it for a moment. "Sold!" hides its question wholly: the English
  lines are centred, the original's stick out on the left;
- "It was a little / adventure, kuma♪" in `text/thoughts_047`: measured, both lines start in the same pixel column; the thin
  I beside the round a only looks shifted at sheet scale;
- the font's small k: its arm is short and its foot long, wherever it stands;
- Kumatan's manner of speaking: "Kumatan" for "I", "kuma" at the end of a line, stretched words with ~;
- wordings settled in the story review: "Neko-tan" beside "Neko-kun" (the original changes too), "By the sheashore" (a
  tongue twister that goes wrong), "What kind of bear... is still just a bear" (a riddle), lines that start in lower case
  because they go on from the line before;
- pictures from the gallery that are cut by the edge of the screen or show a pale border: the player moves them about.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where` (for an issue: which frame or tile, counted row by row
from 1, which text, what is wrong).
