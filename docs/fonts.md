# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/signs.txt` | drawn for this project | MIT, same as the repo | yes | signs the game's font lacks (`'`, `é`, `♥`, narrow brackets, ...) | - |
| `fonts/label.txt` | drawn for this project | MIT, same as the repo | yes | redrawn buttons, tags and banners (`tools/redraw.py`) | - |
| `fonts/tiny.txt` | drawn for this project | MIT, same as the repo | yes | small signs in the scenery (`tools/signs.py`) | - |
| `fonts/LilitaOne-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/lilitaone | OFL 1.1 (`LilitaOne-Regular-OFL.txt`) | yes, as pictures | large signs, textures, headers, movie captions | - |
| `fonts/PatrickHand-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/patrickhand | OFL 1.1 (`PatrickHand-Regular-OFL.txt`) | yes, as pictures | handwritten signs (`tools/signs.py`) | - |

The letters of the text itself are the game's own full-width ones (`kumafont.nftr`), moved by their real width: nothing
to add to the patch, no licence needed.
