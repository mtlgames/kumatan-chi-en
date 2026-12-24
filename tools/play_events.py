"""play_events.py: plays all 422 event scripts of the game from their first line to their last on our build.

    python -X utf8 tools/play_events.py [NAME..] [--jobs 8] [--shots] [--force]        NAME: rabi_a01, or a family (rabi)

Each script runs in its real scene, entered by the warp, with a touch for each text (tools/debug/play_events.lua). It must
come to its end, and every line of it must have been in a window: this finds freezes, lines that are skipped and scenes
that never end, which the string viewer (tools/view.py) cannot. Of the five versions of the hot spring's comment (op 16)
the game shows one, so one is enough. One boot plays many events; logs: work/qa/events/NAME.log. An event that ran on the
same ROM is not played again, and one that failed is played a second time by itself.
--shots waits until each text is typed out and keeps a picture: work/qa/events/shots/NAME_<frame>.png.
Exits non-zero, with the names, if a script fails."""
import argparse
import hashlib
import os
import re
import shutil
import sys
import time

import ndspy.rom

import build
import tour
from kds import Kds
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import pool  # noqa: E402

ROOT, OUT = build.ROOT, build.ROOT / "work/qa/events"
CHOICE, SAY = 0x16, (0x09, 0x0F, 0x10, 0x16)
PARTS = 24  # runs to split the events into: enough to keep all places busy to the end, few enough to save boots


def play(part, names, shots, key):
    """One boot. Writes NAME.log, its first line the key, for each event that has an end in the log."""
    out = OUT / "run" / part
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(build.OUT), "--out", str(out), "--frames", "9000000",
           "--script", "tools/debug/play_events.lua", "--var", f"EVENTS='{' '.join(names)}'"] + (["--var", "WAITSHOT=1"] if shots else [])
    code = pool.run_cmd(cmd, out / "run.txt", 1800)
    if (out / "log.txt").is_file():
        log = (out / "log.txt").read_text(encoding="utf-8", errors="replace")
        for text in re.split(r"(?m)^EVENT (?=\w+$)", log)[1:]:
            if re.search(r"(?m)^EVENT_(END|STUCK) ", text):
                (OUT / f"{text.split()[0]}.log").write_text(f"{key}\n{text}", encoding="utf-8", newline="\n")
    for p in out.glob("*_*_*.png"):
        (OUT / "shots").mkdir(exist_ok=True)
        os.replace(p, OUT / "shots" / p.name)
    return code


def problems(name, kds, key):
    """What is wrong with the last run of an event: [message]."""
    path = OUT / f"{name}.log"
    log = path.read_text(encoding="utf-8") if path.is_file() else ""
    if not log.startswith(key):
        return ["the emulator stopped in it"]
    bad = [] if re.search(r"(?m)^EVENT_END ", log) else ["does not end"]
    seen = {bytes.fromhex(h) for h in re.findall(r"^TEXT \d+ \d \d+x\d+ .* ([0-9a-f]+)$", log, re.M)}
    ops = [op for _, op, _ in kds.cmds if op in SAY]
    ops = [None] * (len(kds.strings) - len(ops)) + ops  # a title before the lines, or none
    was = [not s.strip() or s in seen or s.replace(b"%1", tour.NAME) in seen for s in kds.strings]
    bad += [f"{i} never shown" for i, op in enumerate(ops) if op != CHOICE and not was[i]]
    if CHOICE in ops and not any(w for w, op in zip(was, ops) if op == CHOICE):
        bad.append("no version of the comment shown")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    start = time.monotonic()
    image = build.OUT.read_bytes()
    lua = b"".join((ROOT / f"tools/debug/{n}.lua").read_bytes() for n in ("warp", "lib", "scenes", "textlog", "play_events"))
    key = hashlib.sha1(image + lua + bytes([a.shots])).hexdigest()
    rom = ndspy.rom.NintendoDSRom(image)
    every = sorted(n[4:-4] for n in rom.filenames["data"].files if n.startswith("eve_") and n.endswith(".kds"))
    names = [n for n in every if not a.names or n in a.names or n.split("_")[0] in a.names]
    if not names:
        sys.exit("no such event")
    kds = {n: Kds(bytes(rom.getFileByName(f"data/eve_{n}.kds"))) for n in names}
    OUT.mkdir(parents=True, exist_ok=True)
    if a.force:
        for n in names:
            (OUT / f"{n}.log").unlink(missing_ok=True)
    todo = sorted((n for n in names if problems(n, kds[n], key)), key=lambda n: -len(kds[n].strings))
    parts = min(PARTS, len(todo) // 4 + 1)  # each run plays four or more after its one boot
    runs = {f"p{i:02}": todo[i::parts] for i in range(parts) if todo[i::parts]}
    pool.run_pool(list(runs), lambda p: play(p, runs[p], a.shots, key), a.jobs, retries=0)
    again = [n for n in todo if problems(n, kds[n], key)]
    pool.run_pool(again, lambda n: play(n, [n], a.shots, key), a.jobs, retries=0)
    bad = {n: p for n in names if (p := problems(n, kds[n], key))}
    for n, p in bad.items():
        print(f"{n}: " + "; ".join(p[:6]) + (f" and {len(p) - 6} more" if len(p) > 6 else ""))
    print(f"{len(names) - len(bad)} of {len(names)} events played to their end ({len(todo)} now, {len(again)} twice), "
          f"{sum(len(k.strings) for k in kds.values())} lines, {time.monotonic() - start:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
