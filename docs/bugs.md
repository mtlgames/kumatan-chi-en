# Playtest reports and rulings

Agent playtesters on the release candidate of 2026-12-24, one session for each group of chapters (every step's picture and
state: `work/pt/`). `tools/release.py` stops while a line here is unticked. Tick with what was done, or why nothing was.

The 14 days of the game run in real time, so nobody played them through: a tester starts a new game, the others start in
prepared scenes. All 422 event scripts are played to their last line by `tools/play_events.py`, which the release runs.

## New game, prologue, menus (`work/pt/newgame`)
- [x] step 0005-0006 - the cursor of the name field does not follow the letters. **Fixed:** `name_cursor` in `tools/engine.py`; it stands under the letter typed last, as in the original.
- [x] step 0008-0009 - a birthday of two digits stands at the left edge of its field. **Fixed:** `number_field` in `tools/engine.py`, for month and day; `flow_new_edit` of the tour shows it.

- [x] step 0035 - "Quit" in the shop's menu reads like quitting the game. **Fixed:** the button says "Leave" (`gfx/labels.tsv`).
- [x] step 0038-0040 - the note after a photo is damaged. **Fixed:** see Photos below.
- [x] step 0044 - the icons under Remodel say REFORM. **Fixed:** see Shop below.
- [x] step 0045 - "Makeover" also lists "Music". **No change:** the original puts 音楽 under イメチェン too, and hair and eyes, the rest of the list, are a makeover.
- [x] step 0061 - "Do you really want to delete the data?" is answered with OK and Back, not Yes and No. **No change:** the original has 決定 and 戻る there, and both are clear.

## Rabitan, Neko-kun (`work/pt/rabi_neko`)
- [x] step 0004 - eve_rabi_a01:53, "when Kumatan came in?", but they are outdoors. **Fixed:** "came by".
- [x] step 0006 - eve_rabi_j04:20, "You think so..." reads as a statement. **Fixed:** "You think so...?", as in drama No.1.

## Big Sis Tora, Big Sis Ushi (`work/pt/tora_ushi`)
- [x] step 0006 - eve_tora_a02:14, "Why in the world!?!?" after "It's the director!!!!" reads like half a question. **Fixed:** "As if!!!!", also in eve_tora_k02:19, where Kumatan says it after her.

## Sarujii, Maguro, hot spring (`work/pt/saru_magu_furo`)
- [x] step 0009 - drama 47 "Sarujii's Room": the banner says "Sarujii & Chibi & Chobi", but Chibi and Chobi are not in it. **No change:** the original shows さるじぃと ちび＆ちょび there; the game picks the banner, not the translation.
- [x] step furo/b06/0001 - the last lines with Neko-kun, "Time to get goin', nya." / "Yeah, let's~", do not fit together. **Fixed:** "Wanna get goin', nya?" in all twelve of his scenes (eve_furo_b01 to b12, line 20).

## Endings, credits, extras (`work/pt/good_end`, `low_end`, `low_end2`, `credits`, `extras`)
- [x] step credits/0006 - the save box after "The End" says "Saving your game." while it still waits for "Yes". **Fixed:** arm9:0208D100, "Your game will be saved."
- [x] step credits/0004 - the last page of the staff roll: nothing joins the two developers. **Fixed:** arm9:020B6874, "and Ashinaga Ojisan", as in the movie.

## Shop and items (`work/pt/shop`)
- [x] step 0010 - the icon says REFORM where the button says Remodel. **Fixed:** the badges REFORM and ATHLETIC are REMODEL and PLAY now (D16).
- [x] step 0030 - the tutorial "Earning Money" says "trick props", the button "Practice props". **Fixed:** eve_sumo_c03:9 names the button's goods.
- [x] step 0042 - "Place it here?", but no spot was chosen. **Fixed:** "Place this furniture?", and the same for playthings and food (arm9:0208D5CC, 0208D4BC, 0208D544).
- [x] step 0044-0046 - a removed item "will be taken off the list", but it stays there as owned. **Fixed:** "will be put away" (arm9:0208E254, 0208D958). For practice props the list is real, so that text stays.
- [x] step 0053 - Remodel asks "Make this change?", its button says "Place". **No change:** the original asks 変更します over the button 設置 too, and walls are changed, not placed.
- [x] step 0060 - "That furniture can't be removed." is closed with "Yes". **Fixed:** the button is OK now, also under "Your game will be saved." (the last hooks but one of `HOOKS` in `tools/engine.py`).
- [x] step 0054 - the tag "In use" reads as one word. **Fixed:** a wider blank in all tags (`tag` in `tools/redraw.py`).

## Practice, shows, thoughts, photos (`work/pt/thoughts`)
- [x] step 0012 - the note after a photo: the top of "Framing" is cut off. **Fixed:** two rows lower on its board (`PHOTO` in `tools/textures.py`); the new `flow_photo` of the tour shows the note.
- [x] step 0012 - the same note: "ShutterChance" reads as one word. **Fixed:** two more pixels between them.
- [x] step 0035 - the blue tag in the show's setup: "Kumatan Show" runs into its border. **Fixed:** "Show", beside the tag "Practice" of the other list.
- [x] step 0020 - the album title "Bed Kumatan" reads oddly. **No change:** some twenty titles are made the same way (Poster Kumatan, Clock Kumatan, Sofa Kumatan), as in the Japanese (〜でくまたん), and photos of her at a thing are named after the thing.
- [x] step lesson/0003 - the news "Harmonica: done wrong!" is stiff. **Fixed:** "used wrong!" (arm9:020B4874, 020B4994), like "It seems she used it wrong".
- [x] step show/0002 - the shout "Can't wait for the next one" has no end mark. **No change:** the Japanese has none either, and other shouts of both games have none.
