# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md §Step 0: the template's `docs/status.json` check for phase 0 needs nested quotes (doctor's `--smoke`); a small `tools/setup_check.py` that builds, then runs doctor and `emu.py --smoke` side by side, avoids them and is faster.
- pipeline.md §Recon: a 4 KB run of zeros in arm9 was a pool of empty strings, one per 4 bytes, with 1056 pointers into it. Count pointers into a zero run before calling it free.
- graphics.md §Find the source: 512x384 NDS pictures can come as three NSCR strips over one 4bpp NCGR, each strip counting tiles from its own 0x8000-byte bank; drawn from one base they look right but with scrambled colours.
- graphics.md §Survey: the opening movie (Mobiclip `.mods`) had credits inside the video; a static file sweep misses them, so also let the title screen idle.
- platform-nds.md §Emulator: on Windows the first DeSmuME boot of a freshly written 64 MB ROM took 23 s against 6-10 s for an existing file (probably the virus scan). Skip the write when the built image hasn't changed.
- emulator-qa.md §Debug tool: DeSmuME's JIT misses Lua exec hooks (one at the scene switch never fired). A warp needs none: on frame 1, before the game's code has run, write a small stub into free space and patch one call in RAM to it.
- emulator-qa.md §Debug tool: C++ games keep scenes on the heap, so a fixed RAM byte is a bad proof flag. Let the warp check the live objects (vtable addresses are constant) and write the result to one byte of its own.
- emulator-qa.md §Debug tool: forcing a scene from another one left its objects behind and crashed DeSmuME (exit 139). Enter from the title, where the game itself changes scene.
- emulator-qa.md §Debug tool: some objects (Game, on NDS) are in DTCM at 0x027E0000; a pointer check that accepts only main RAM rejects them.
- pipeline.md §Identity: `assert new == orig` on a 64 MB image makes pytest spend half a minute printing the difference; compare first, then assert the bool, and test each part on its own to name the broken one.
- pipeline.md §Identity: an identity test also passes when the build ignores its parts; add a test that edits one part of each kind and checks that only those bytes change.
- emulator-qa.md §String viewer: overwrite a loaded script's commands with a loop of "say" and point its strings at buffers refilled from Lua; about 40 frames a string, no hooks.
