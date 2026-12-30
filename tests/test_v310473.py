"""v3.10.473: keyboard shortcuts re-checked.

Ctrl+Shift+/ is reported by a real keyboard as key "?",
not "/", so Ctrl+? never opened the ? sheet on phone or
desktop despite the rulebook saying it should; on desktop
Ctrl+/ itself was dead too (the press arrives with a
control char, so normalize saw only the keysym name
"slash"/"question").  And Win/Super combos on desktop
resolved through the Cmd mapping: Win+N opened a new
card, Win+V pasted a photo and Win+Z undid a grade
behind the OS surface they belong to.
"""
import pathlib
import shutil
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class CtrlQuestionOpensSheet(unittest.TestCase):
    def test_core_ctrl_question(self):
        action = f.shortcut_action
        self.assertEqual(action("?", ctrl=True, shift=True),
                         "shortcuts")
        self.assertEqual(action("?", ctrl=True), "shortcuts")
        self.assertEqual(action("?", meta=True, shift=True),
                         "shortcuts")
        self.assertEqual(action("？", ctrl=True, shift=True),
                         "shortcuts")  # fullwidth twin
        self.assertEqual(action("/", ctrl=True), "shortcuts")
        self.assertEqual(action("/", ctrl=True, shift=True),
                         "shortcuts")
        # While typing, Ctrl+? still opens the sheet (only
        # Ctrl+Z/V stay text undo/paste there).
        self.assertEqual(
            action("?", ctrl=True, shift=True, typing=True),
            "shortcuts")
        # Other Ctrl+Shift combos still belong to the OS.
        for key in ("Z", "N", "F", "K", "V"):
            self.assertIsNone(
                action(key, ctrl=True, shift=True), key)

    def test_mobile_mirror(self):
        self.assertIn('"?": "shortcuts"', JS)
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        script = (
            "const m = require(process.argv[1]);"
            "const out = ["
            "m.shortcutAction('?', {ctrl:true, shift:true}),"
            "m.shortcutAction('?', {ctrl:true}),"
            "m.shortcutAction('Z', {ctrl:true, shift:true})];"
            "process.stdout.write(JSON.stringify(out));")
        proc = subprocess.run(
            [node, "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout,
                         '["shortcuts","shortcuts",null]')


class DesktopSlashAndWinKey(unittest.TestCase):
    def test_ctrl_slash_keysyms_normalize(self):
        # Ctrl+/ and Ctrl+? arrive with a control char.
        self.assertEqual(
            app.normalize_shortcut_key("slash", "\x1f"), "/")
        self.assertEqual(
            app.normalize_shortcut_key("question", "\x1f"), "?")
        # Plain presses keep working through the char.
        self.assertEqual(
            app.normalize_shortcut_key("slash", "/"), "/")
        self.assertEqual(
            app.normalize_shortcut_key("question", "?"), "?")
        act = app.desktop_shortcut_action
        self.assertEqual(
            act(app.normalize_shortcut_key("slash", "\x1f"),
                ctrl=True), "shortcuts")
        self.assertEqual(
            act(app.normalize_shortcut_key("question", "\x1f"),
                ctrl=True, shift=True), "shortcuts")

    def test_win_super_combos_belong_to_os(self):
        act = app.desktop_shortcut_action
        for platform in ("win32", "linux"):
            for key in ("n", "v", "z", "f", "k", "/", "?"):
                self.assertIsNone(
                    act(key, meta=True, platform=platform),
                    (platform, key))
            # Ctrl combos are untouched on those platforms.
            self.assertEqual(
                act("n", ctrl=True, platform=platform),
                "new_card")
            self.assertEqual(
                act("z", ctrl=True, platform=platform), "undo")
        # Meta stays Cmd on macOS.
        self.assertEqual(
            act("z", meta=True, platform="darwin"), "undo")
        self.assertEqual(
            act("?", meta=True, shift=True,
                platform="darwin"), "shortcuts")


class VersionConsistent(unittest.TestCase):
    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
