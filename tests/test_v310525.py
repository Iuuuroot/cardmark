"""Keyboard shortcuts re-checked, one press one action
and Shift is not plain.

Shift+Space (scroll-up) revealed the answer and
Shift+Right (extend-selection) skipped the card, though
Shift+letter already refused to be the plain shortcut.
Win/Super combos on the phone/browser acted as Ctrl
combos behind the OS surface (desktop fixed that in
v3.10.473).  NumLock-off keypad navigation was dead on
desktop (KP_Right did nothing, menus ignored KP_ arrows)
while the keypad grades.  A held Enter activated a
focused phone button/label on every auto-repeat, and
desktop Ctrl+Shift+V / held Ctrl+V pasted a photo
through the bind_all twin the core mapping rejects.
Look-alike keys (Arabic-layout ١-٤, French ², Cyrillic
с/х for C/X) did nothing while fullwidth twins worked.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class Shortcuts525(unittest.TestCase):
    def test_shift_named_keys_are_not_plain(self):
        a = f.shortcut_action
        self.assertIsNone(a(" ", shift=True))
        self.assertIsNone(a("Space", shift=True))
        self.assertIsNone(a("ArrowRight", shift=True))
        self.assertIsNone(a("Right", shift=True))
        # Plain keys and the listed Shift symbols still work;
        # Shift+digit grades (AZERTY), Shift+Esc closes.
        self.assertEqual(a(" "), "reveal")
        self.assertEqual(a("ArrowRight"), "next")
        self.assertEqual(a("Escape", shift=True), "close")
        self.assertEqual(a("1", shift=True), "grade_1")
        self.assertEqual(a("?", shift=True), "shortcuts")
        self.assertEqual(a("*", shift=True), "starred")
        self.assertEqual(a("R", shift=True), "read_slow")
        # Desktop inherits the same rulebook.
        self.assertIsNone(
            app.desktop_shortcut_action(" ", shift=True))
        self.assertIsNone(
            app.desktop_shortcut_action("Right", shift=True))

    def test_lookalike_keys_are_the_listed_keys(self):
        a = f.shortcut_action
        self.assertEqual(a("١"), "grade_1")
        self.assertEqual(a("٢", options_visible=True),
                         "option_1")
        self.assertEqual(a("²"), "grade_2")
        self.assertEqual(a("с"), "choice")   # Cyrillic es
        self.assertEqual(a("х"), "exam")     # Cyrillic ha
        self.assertEqual(a("у"), "today")    # Cyrillic u
        self.assertEqual(a("і"), "stats")    # Cyrillic i
        self.assertEqual(a("κ"), "mistakes")  # Greek kappa
        self.assertEqual(a("А", options_visible=True),
                         "option_0")
        self.assertIsNone(a("А", shift=True,
                            options_visible=True))
        self.assertEqual(a("Т", shift=True), "theme")
        # Genuinely different letters still do nothing.
        self.assertIsNone(a("д"))
        self.assertIsNone(a("λ"))
        # Desktop pre-check folds the same twin.
        self.assertEqual(
            app.desktop_shortcut_action("Т", shift=True),
            "theme")

    def test_keypad_navigation_is_the_same_keyboard(self):
        self.assertEqual(
            app.normalize_shortcut_key("KP_Right", ""), "Right")
        self.assertEqual(
            app.desktop_shortcut_action(
                app.normalize_shortcut_key("KP_Right", "")),
            "next")
        for keysym, name in (("KP_Left", "Left"),
                             ("KP_Up", "Up"),
                             ("KP_Down", "Down"),
                             ("KP_Home", "Home"),
                             ("KP_End", "End"),
                             ("KP_Prior", "Prior"),
                             ("KP_Next", "Next")):
            self.assertEqual(
                app.normalize_shortcut_key(keysym, ""), name)
        src = read("flashdrill_app.py")
        for bind in ('"<KP_Left>"', '"<KP_Right>"',
                     '"<KP_Up>"', '"<KP_Down>"',
                     '"<KP_Home>"', '"<KP_End>"',
                     '"<KP_Prior>"', '"<KP_Next>"'):
            self.assertIn(bind, src)

    def test_paste_twin_obeys_core_rules(self):
        src = read("flashdrill_app.py")
        self.assertIn("_repeat_checked=False", src)
        self.assertIn("state & 0x1 or state & 0x88", src)
        self.assertIn("_repeat_checked=True", src)
        # Shift/Alt/Super+V never reaches the clipboard,
        # even with no focus/sheet state to consult.
        class Ev:
            def __init__(self, state):
                self.state = state
                self.keysym = "V"
        fake = object.__new__(app.FlashdrillApp)
        for state in (0x1, 0x8, 0x40, 0x88):
            self.assertIsNone(
                app.FlashdrillApp._on_paste_key(fake, Ev(state)))

    def test_mobile_mirror_via_node(self):
        script = """
const m = require("./mobile/app.js");
const assert = require("assert");
assert.equal(m.shortcutAction(" ", {shift:true}), null);
assert.equal(m.shortcutAction("ArrowRight",
  {shift:true}), null);
assert.equal(m.shortcutAction(" "), "reveal");
assert.equal(m.shortcutAction("١"), "grade_1");
assert.equal(m.shortcutAction("²"), "grade_2");
assert.equal(m.shortcutAction("с"), "choice");
assert.equal(m.shortcutAction("д"), null);
assert.equal(m.cmdKeyPlatform("MacIntel"), true);
assert.equal(m.cmdKeyPlatform("Win32"), false);
assert.equal(m.cmdKeyPlatform("Linux x86_64"), false);
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)
        js = read("mobile", "app.js")
        # Win/Super gated at dispatch; held Enter swallowed
        # in capture except multiline fields.
        self.assertIn("meta: e.metaKey && cmdKeyPlatform(", js)
        self.assertIn('e.key !== "Enter" || !e.repeat', js)
        self.assertIn('el.tagName === "TEXTAREA"', js)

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
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
