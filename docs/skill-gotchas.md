# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md §Step 0: the template's `docs/status.json` check for phase 0 needs nested quotes (doctor's `--smoke`); a small `tools/setup_check.py` that builds, then runs doctor and `emu.py --smoke` side by side, avoids them and is faster.
- pipeline.md §Recon: a 4 KB run of zeros in arm9 was a pool of empty strings, one per 4 bytes, with 1056 pointers into it. Count pointers into a zero run before calling it free.
- graphics.md §Find the source: 512x384 NDS pictures can come as three NSCR strips over one 4bpp NCGR, each strip counting tiles from its own 0x8000-byte bank; drawn from one base they look right but with scrambled colours.
- graphics.md §Survey: the opening movie (Mobiclip `.mods`) had credits inside the video; a static file sweep misses them, so also let the title screen idle.
- platform-nds.md §Emulator: on Windows the first DeSmuME boot of a freshly written 64 MB ROM took 23 s against 6-10 s for an existing file (probably the virus scan). Skip the write when the built image hasn't changed.
