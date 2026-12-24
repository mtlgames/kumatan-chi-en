"""centre.py: are the texts in the centre of their boxes? Measured on the tour's last frames (work/qa/run/SCENE/final.png)
with the skill's inkbox.py, for every button, sign and question listed in BOXES. Exits 1 when one is off by more than 2 px.

    python -X utf8 tools/centre.py"""
import subprocess
import sys

import build
from skill import SCRIPTS

LEFT, RIGHT, MIDDLE = 34, 146, 90            # x of the inside of a button (76 px) in the menus of large buttons
SIGN = (20, 60, 216, 80)                     # the hanging board on the upper screen
QUESTION = (30, 218, 192, 42)                # the box with a question on the lower screen


def grid(*cells):
    """Buttons by (x, row): the rows of large buttons are 32 px apart."""
    return [(x, 248 + 32 * row, 76, 15) for x, row in cells]


def pair(left, right, y):
    """The two buttons at the bottom, by the middle of each."""
    return [(left - 36, y, 72, 14), (right - 36, y, 72, 14)]


LISTED, ASKED, INFO = pair(64, 168, 349), pair(76, 180, 349), pair(72, 184, 337)
BOXES = {
    "file": [SIGN, *ASKED],
    "name": [SIGN],
    "profile": [SIGN],
    "options": [SIGN],
    "item": [SIGN, *grid((LEFT, 0), (RIGHT, 0), (LEFT, 1), (RIGHT, 1), (LEFT, 2), (RIGHT, 2))],
    "item_info": [SIGN, *INFO],
    "shop": grid((LEFT, 0), (RIGHT, 0), (LEFT, 1), (RIGHT, 1), (MIDDLE, 2)),
    "shop_list": LISTED,
    "shop_info": INFO,
    "shop_sell_photo": INFO,
    "save": [SIGN, QUESTION, *ASKED],
    "save_quit": [SIGN, QUESTION, *ASKED],
    "lesson_menu": [SIGN, *grid((MIDDLE, 0), (MIDDLE, 1), (MIDDLE, 2))],
    "lesson_tools": [SIGN, *LISTED],
}


def measure(scene, rects):
    shot = build.ROOT / f"work/qa/run/{scene}/final.png"
    if not shot.is_file():
        return f"{scene}: no shot, run tools/tour.py"
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/inkbox.py", str(shot), *(",".join(map(str, b)) for b in rects)],
                       capture_output=True, encoding="utf-8")
    return f"{scene}:\n{r.stdout}{r.stderr}" if r.returncode else ""


def main():
    bad = [m for m in (measure(s, b) for s, b in BOXES.items()) if m]
    print("\n".join(bad))
    print(f"{sum(map(len, BOXES.values()))} boxes in {len(BOXES)} scenes, {len(bad)} scenes with a text off centre")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
