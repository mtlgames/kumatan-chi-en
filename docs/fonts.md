# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/signs.txt` | drawn for this project | MIT, same as the repo | yes | signs the game's font lacks (`'`, `é`, `♥`, narrow brackets, ...) | - |

The letters themselves are the game's own full-width ones (`kumafont.nftr`), moved by their real width: nothing to add
to the patch, no licence needed.
