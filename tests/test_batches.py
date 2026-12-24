"""The text checks find what they are there for, and a review report turns into the fixes it asks for."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import findings  # noqa: E402


def problems(jp, en, box="bubble"):
    entry = {"id": "arm9:00000000", "jp": jp, "en": en, "box": box, "speaker": "kuma"}
    return " / ".join(batches.problems(entry, en, batches.glossary()))


def test_good_lines_pass():
    assert problems("おはよう", "Good morning!") == ""
    assert problems("くまたん　おなかすいた", "Kumatan's hungry.") == ""


def test_bad_lines_are_found():
    assert "Kumatan" in problems("くまたん　おなかすいた", "I'm hungry.")
    assert problems("おはよう", "おはよう") and problems("おはよう", "")
    assert problems("%1さん！", "Hello there!")
    assert "px" in problems("おはよう", "A line that is much too long for the bubble it has to go in")


def test_a_report_becomes_fixes(tmp_path):
    report = tmp_path / "r.md"
    report.write_text("#### Critical\nNone.\n#### Important\n"
                      "- `eve_x_a01:3` - gist - wrong - `Better line`\n- `eve_x_a01:4, 5` - gist - no suggestion\n"
                      "#### Minor\n- `arm9:0208D2A4` - gist - stiff - `Nicer`\n### Assessment\n`issue` - `eve_x_a01:3`\n",
                      encoding="utf-8")
    known = {f"eve_x_a01:{n}": {} for n in range(9)} | {"arm9:0208D2A4": {}}
    got = findings.findings(report, known)
    assert [(level, ids) for level, ids, *_ in got] == [
        ("important", ["eve_x_a01:3"]), ("important", ["eve_x_a01:4", "eve_x_a01:5"]), ("minor", ["arm9:0208D2A4"])]
    assert got[0][2] == "Better line" and got[2][2] == "Nicer"


def test_repeated_lines_get_the_same_fix():
    entries = {"a": {"jp": "はい", "en": "Yes"}, "b": {"jp": "はい", "en": "Yes"}, "c": {"jp": "はい", "en": "Aye"}}
    assert findings.repeats({"a": "Yep"}, entries) == {"a": "Yep", "b": "Yep"}
