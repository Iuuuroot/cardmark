"""v3.10.610: shortcuts/gestures re-checked, chorded clicks.

Drag gestures already refused Ctrl/Alt/Meta chords, but a
chorded click still ran the button under it on phone and
desktop — grading, deleting, toggling, picking, opening —
behind the OS/browser menu the chord was for.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopChordClick(unittest.TestCase):
    def test_chord_detection(self):
        self.assertFalse(app.pointer_chord_blocked(0))
        # Shift+click stays a plain click, like the drag rule.
        self.assertFalse(app.pointer_chord_blocked(0x1))
        # Caps/Num/Scroll Lock and button bits are not chords.
        self.assertFalse(
            app.pointer_chord_blocked(0x2 | 0x10 | 0x20))
        self.assertFalse(
            app.pointer_chord_blocked(0x100 | 0x200 | 0x400))
        for state in (0x4, 0x8, 0x80, 0x40, 0x4 | 0x1,
                      0x40 | 0x100):
            self.assertTrue(
                app.pointer_chord_blocked(state), hex(state))

    def test_chord_event(self):
        class Event:
            def __init__(self, state):
                self.state = state

        self.assertTrue(app.pointer_chord_event(Event(0x4)))
        self.assertFalse(app.pointer_chord_event(Event(0x1)))
        self.assertFalse(app.pointer_chord_event(object()))

    def test_desktop_wiring(self):
        src = read("flashdrill_app.py")
        # Button press + release, segmented, switch press /
        # drag / release, popover, dropdown, dashboard,
        # toast, theme pick, search choose, browser jump.
        self.assertGreaterEqual(
            src.count("pointer_chord_event("), 13)
        self.assertIn(
            "or pointer_chord_event(event):", src)
        self.assertIn(
            "and not pointer_chord_event(event)", src)
        self.assertIn(
            "lambda _e: None if pointer_chord_event(_e)",
            src)


class MobileMirror(unittest.TestCase):
    def test_phone_chord_click(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const cases=[{ctrlKey:true},{altKey:true},"
            "{metaKey:true},{ctrlKey:true,shiftKey:true},"
            "{shiftKey:true},{},null,undefined];"
            "console.log(JSON.stringify("
            "cases.map(e=>m.pointerChordClick(e))))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            True, True, True, True, False, False, False,
            False])

    def test_phone_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function pointerChordClick(e)", js)
        self.assertIn(
            "if (!pointerChordClick(e)) return;", js)
        self.assertIn(
            "'button, label[role=\"button\"], '", js)
        self.assertIn(
            "el.matches('[id$=\"-sheet\"], #sheet')", js)
        # Capture phase: no control handler runs.
        self.assertIn("e.stopPropagation();\n  }, true);",
                      js)

    def test_mobile_suite(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.610 shortcuts/gestures tests OK",
            out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{version} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.605 —", notes)


if __name__ == "__main__":
    unittest.main()
