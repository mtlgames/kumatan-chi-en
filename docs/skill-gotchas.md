# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md §Step 0: the template's `docs/status.json` check for phase 0 needs nested quotes (doctor's `--smoke`); a small `tools/setup_check.py` that builds, then runs doctor and `emu.py --smoke` side by side, avoids them and is faster.
- platform-nds.md §Emulator: on Windows the first DeSmuME boot of a freshly written 64 MB ROM took 23 s against 6-10 s for an existing file (probably the virus scan). Skip the write when the built image hasn't changed.
