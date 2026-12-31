"""v3.10.595: shortcuts/gestures re-checked, desktop
chords belong to the system and a dragged finger does
not move the quick-search pick.

A bare <Escape> binding matches every chord, so
Ctrl/Alt+Escape closed the sheet behind the OS surface;
search/browser result navigation swallowed
Shift/Ctrl/Alt+Arrow/Page/Home/End; Ctrl+Enter in the
new-card answer saved; a middle-button chord mid-press
still activated a button/switch; and touch-scrolling
the phone quick-search list dragged its highlight.
"""
import json
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class Event:
    def __init__(self, state):
        self.state = state


# Tk state masks: Shift 0x1, Caps 0x2, Ctrl 0x4,
# Alt 0x8, Meta/Super 0x40, AltGr 0x80.
class CloseKeyEvent(unittest.TestCase):
    def test_plain_and_shift_close(self):
        self.assertTrue(app.close_key_event(Event(0)))
        self.assertTrue(app.close_key_event(Event(0x1)))
        self.assertTrue(app.close_key_event(Event(0x2)))
        self.assertTrue(app.close_key_event(object()))

    def test_os_chords_do_not_close(self):
        for state in (0x4, 0x8, 0x40, 0x80, 0x5, 0x9, 0x41):
            self.assertFalse(
                app.close_key_event(Event(state)), hex(state))

    def test_every_escape_binding_guarded(self):
        src = read("flashdrill_app.py")
        lines = src.splitlines()
        for i, line in enumerate(lines):
            if '"<Escape>"' in line and "lambda" in line:
                window = "\n".join(lines[i:i + 3])
                self.assertIn("close_key_event", window, line)
        # multi-line window bindings too
        self.assertEqual(
            src.count("close_key_event(_e)"),
            src.count('bind("<Escape>"'))


class ExtendKeyEvent(unittest.TestCase):
    def test_shift_alone_extends(self):
        self.assertTrue(app.extend_key_event(Event(0x1)))
        self.assertTrue(app.extend_key_event(Event(0x3)))

    def test_other_chords_do_not(self):
        for state in (0, 0x4, 0x5, 0x9, 0x41, 0x81):
            self.assertFalse(
                app.extend_key_event(Event(state)), hex(state))


class Wiring(unittest.TestCase):
    def test_search_browser_nav_plain_only(self):
        src = read("flashdrill_app.py")
        # no bare move lambda left in either dialog
        self.assertNotIn(
            'entry.bind("<Down>", lambda _e: move(1))', src)
        self.assertNotIn(
            'listbox.bind("<Down>", lambda _e: move(1))', src)
        self.assertIn("extend_key_event(_e)", src)
        # Ctrl+Home/End intentional jump kept
        self.assertIn('entry.bind("<Control-Home>"', src)

    def test_new_card_enter_plain_only(self):
        src = read("flashdrill_app.py")
        block = src.split('entries["new_card_answer"].bind(', 1)[1]
        self.assertIn("plain_key_event(_e)", block[:200])

    def test_middle_chord_cancels(self):
        src = read("flashdrill_app.py")
        self.assertEqual(
            src.count(
                'bind("<ButtonPress-2>", self._on_chord_cancel)'),
            2)
        self.assertEqual(
            src.count(
                'bind("<ButtonPress-3>", self._on_chord_cancel)'),
            2)

    def test_palette_hover_free_pointer_only(self):
        src = read("mobile", "app.js")
        block = src.split(
            'row.addEventListener("pointermove"', 1)[1][:500]
        self.assertIn("if (e.buttons) return;", block)


class VersionConsistency(unittest.TestCase):
    def test_versions_agree(self):
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            f.__version__)
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(
            js.count(f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
