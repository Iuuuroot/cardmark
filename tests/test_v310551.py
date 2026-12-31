"""v3.10.551: shortcuts/gestures re-checked, a held key
and a held finger act once and only where they started
(plain words).

Win/Super+N reached the phone page as plain N and skipped
a card behind the OS surface; desktop holding 1 then
pressing Shift renamed the held key's auto-repeat to
"exclam" and Shift+1 graded the next card without the
digit being released; a card swipe released after a
sheet/page opened over it (or the assessment lock landed
mid-swipe) still graded behind it; and a sheet drag whose
first move jittered sideways was cancelled for the whole
touch.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopRepeatGuardTest(unittest.TestCase):
    def test_shift_renaming_held_key_is_still_repeat(self):
        guard = app.KeyRepeatGuard()
        self.assertFalse(guard.press("1", now=0.0))
        # Shift lands while 1 is held: auto-repeat now
        # reports "exclam", and Shift+1 would grade again.
        self.assertTrue(guard.press("exclam", now=0.2))
        self.assertTrue(guard.press("exclam", now=0.4))
        # Releasing Shift first reports "1"; that release
        # frees the key, so a fresh press grades again.
        guard.release("1")
        self.assertFalse(guard.press("exclam", now=0.6))
        guard.release("exclam")
        self.assertFalse(guard.press("1", now=0.8))

    def test_capital_and_shifted_symbols_are_same_key(self):
        guard = app.KeyRepeatGuard()
        self.assertFalse(guard.press("r", now=0.0))
        self.assertTrue(guard.press("R", now=0.2))
        guard.release("R")
        self.assertFalse(guard.press("slash", now=0.4))
        self.assertTrue(guard.press("question", now=0.6))

    def test_keypad_is_a_separate_physical_key(self):
        guard = app.KeyRepeatGuard()
        self.assertFalse(guard.press("1", now=0.0))
        self.assertFalse(guard.press("KP_1", now=0.2))
        self.assertTrue(guard.press("KP_1", now=0.4))


class MobileMirrorTest(unittest.TestCase):
    def test_mobile_shortcuts_and_gestures(self):
        script = r"""
const m = require("./mobile/app.js");
const assert = require("node:assert");
// Win/Super is the OS's, never plain and never Cmd.
assert.equal(m.shortcutAction("n", { superKey: true }), null);
assert.equal(m.shortcutAction(" ", { superKey: true }), null);
assert.equal(m.shortcutAction("1", { superKey: true }), null);
assert.equal(m.shortcutAction("Escape",
  { superKey: true }), null);
assert.equal(m.shortcutAction("n"), "next");
assert.equal(m.shortcutAction("n", { meta: true }), "new_card");
// Ambiguous first sheet move waits; clear travel decides.
assert.equal(m.sheetDragIntent({ dx: 7, dy: 2 }), null);
assert.equal(m.sheetDragIntent({ dx: 10, dy: 7 }), null);
assert.equal(m.sheetDragIntent(
  { dx: 2, dy: -7, fromHandle: true }), null);
assert.equal(m.sheetDragIntent({ dx: 30, dy: 20 }), "scroll");
assert.equal(m.sheetDragIntent({ dx: 0, dy: -20 }), "scroll");
assert.equal(m.sheetDragIntent(
  { dx: 2, dy: 20, scrollTop: 0 }), "drag");
assert.equal(m.sheetDragIntent(
  { dx: 2, dy: 20, scrollTop: 50 }), "scroll");
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("superKey: e.metaKey && !cmdKey", js)
        self.assertIn("meta: cmdKey,", js)
        # Swipe only grades on the surface it started on.
        self.assertIn("!anySheetOpen() && !assessmentBlocked()",
                      js)
        self.assertIn("if (!swipeGradeable()) return;", js)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            # v3.10.556: notes keep only the latest five;
            # the v551 entry lives in CHANGELOG now.
            self.assertIn(
                "v3.10.551 — Shortcuts and gestures re-checked",
                read("CHANGELOG.md"))
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
