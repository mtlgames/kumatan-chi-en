# Kumatanchi - English fan translation v{VERSION}

Unofficial English translation patch for **Kumatanchi** (くまたんち, Nintendo DS, Vanillaware / Dimple, 2008). This zip holds
the patch only, no game: you need your own dump of the Japanese cartridge.

## How to patch

With a program: open Delta Patcher (or xdelta UI), choose your dump, choose the `.xdelta` file, apply. With the command
line (xdelta3):

    xdelta3 -d -B 67108864 -s "Kumatan Chi (Japan).nds" "Kumatanchi_EN_v{VERSION}.xdelta" "Kumatanchi (English).nds"

- Your dump, before (No-Intro name `Kumatan Chi (Japan).nds`): {BASE}
- After patching: {PATCHED}

If the first line does not match your file, the patch will not work on it.

**Start the patched game from power-on.** Savestates of the Japanese game bring its old text and pictures along. Saves made
inside the game work.

## What is translated

| Part | Status |
|---|---|
| Story: all 422 scenes, prologue and endings | Translated |
| Menus, items, shop, tutorials, news, practice and shows | Translated |
| Buttons, banners and signs drawn as pictures | Translated (redrawn) |
| Name entry | Translated; opens on the English letters, the kana pages are still there |
| Credits, in the staff roll and in the opening movie | Translated (the movie's as captions on the lower screen) |
| Title logo くまたんち | Left in Japanese: there is no official English logo |
| Voices and songs | Left in Japanese (sound) |

## Good to know

- The game runs on the clock of your console or emulator: Kumatan's stay lasts 14 real days.
- Tested in DeSmuME. Not tested on a real DS.
- The readings of a few names in the credits are guesses, as the originals give no reading.

## Problems and corrections

Please report them at https://github.com/mtlgames/kumatan-chi-en/issues, best with a savestate or a screenshot.

## Credits and licence

Kumatanchi is (c) 2008 Vanillaware / Dimple; this project is not affiliated with them. Please do not share patched ROMs.
Tools and English text: MIT. Fonts for redrawn pictures: Lilita One and Patrick Hand (SIL Open Font License 1.1).
The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
