"""v3.10.565: shortcuts and gestures re-checked, chords
belong to the system and a held key acts once.

Ctrl/Alt/Meta/Shift chords were swallowed as plain
navigation/activation on both ends (Ctrl+Home in quick
search, Shift+Arrow text selection, Alt+Arrow history,
Ctrl+Space IME toggle on labels/buttons, Ctrl+Enter typed
submit, Ctrl/Alt+arrows on segmented/switch/dropdown);
holding Space on a file label re-opened the picker on
every repeat; a right-click chord mid-gesture left the
press live so releasing after the menu could still grade,
close or activate.  Intentional chords (search
Ctrl+Home/End, browser Shift+Down extend, Shift+Esc)
keep working.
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


class DesktopChords(unittest.TestCase):
    def test_chord_detection(self):
        self.assertFalse(app.key_chord_blocked(0))
        # Caps/Num/Scroll Lock are not chords.
        self.assertFalse(app.key_chord_blocked(0x2 | 0x10 | 0x20))
        for state in (0x1, 0x4, 0x8, 0x40, 0x80, 0x4 | 0x1):
            self.assertTrue(app.key_chord_blocked(state))

    def test_plain_key_event(self):
        class E:
            def __init__(self, state):
                self.state = state
        self.assertTrue(app.plain_key_event(E(0)))
        self.assertTrue(app.plain_key_event(E(0x2)))
        self.assertFalse(app.plain_key_event(E(0x4)))
        self.assertTrue(app.plain_key_event(object()))

    def test_intentional_chords_kept(self):
        src = read("flashdrill_app.py")
        self.assertIn('entry.bind("<Control-Home>"', src)
        self.assertIn('entry.bind("<Shift-Down>"', src)
        # Activation/nav guards wired on custom controls.
        self.assertGreaterEqual(src.count("plain_key_event("), 20)
        self.assertIn('"<ButtonPress-3>", self._on_chord_cancel',
                      src)


class MobileMirror(unittest.TestCase):
    def test_mobile_chords_and_gesture_cancel(self):
        script = (
            "const m=require('./mobile/app.js');"
            "console.log(JSON.stringify(["
            "m.plainKeyPress({}),"
            "m.plainKeyPress({ctrlKey:true}),"
            "m.plainKeyPress({shiftKey:true}),"
            "m.paletteNavIndex('Home',5,40,{modified:true}),"
            "m.paletteNavIndex('Home',5,40),"
            "m.listNavIndex('ArrowDown',0,100,{modified:true}),"
            "m.gridNavIndex('ArrowRight',0,24,2,{modified:true}),"
            "m.resultNavIndex('End',0,30,{modified:true}),"
            "m.searchKeyAction('Enter',{count:3,modified:true}),"
            "m.searchKeyAction('Enter',{count:3})]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            True, False, False, 5, 0, None, None, None, None,
            "open-first"])
        src = read("mobile", "app.js")
        self.assertIn("e.repeat || !plainKeyPress(e)", src)
        for surface in ("cardEl", "sheet", "page", "canvas"):
            self.assertIn(
                f'{surface}.addEventListener("contextmenu"', src)


class VersionConsistency(unittest.TestCase):
    def test_version_everywhere(self):
        version = f.__version__
        self.assertTrue(version.startswith("3.10."))
        self.assertEqual(
            json.loads(read("package.json"))["version"], version)
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f'const CACHE = "cardmark-v{version}";',
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        changelog = read("CHANGELOG.md")
        self.assertIn(f"## [{version}]", changelog)
        top = changelog.split("## [", 2)[1]
        self.assertIn("plain words", top)
        self.assertIn("Gemini photo cards", top)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)


if __name__ == "__main__":
    unittest.main()
