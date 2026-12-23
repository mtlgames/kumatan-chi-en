# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next (phase 0, setup, done 2026-12-23). Last build: byte-identical to the original.
- **Done:** repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts, boot route to the save-file screen, container identity test (`tests/test_build.py`).
- **Next:** phase 1, `docs/re/`. First look at the files (1252 in NitroFS, no overlays, everything under `/data`; roles are guesses until proven):
  - 422 `.kds` (magic `KDSB`): event scripts by name (`eve_epil_a01`...), probably the dialogue.
  - `kumafont.nftr`, `kumafont_e.nftr`: fonts. What `_e` is for is unknown.
  - 203 pairs of `.mbs` (`FMBS`) and `.ftx` (`FTEX`, NTFT textures inside): character animation.
  - 120 NCGR / 109 NCLR / 173 NSCR / 9 NCER / 9 NANR: backgrounds and interface, the likely home of text drawn as graphics.
  - `op.mods`: Mobiclip opening movie. `sound_data.sdat`: sound.
  - Japanese seen so far: title logo, "touch the screen" prompt, the save-file screen; also the cartridge banner title (icon menu).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
