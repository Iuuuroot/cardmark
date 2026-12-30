"""v3.10.446: keyboard shortcuts, docs match keys.

U undid the last grade on desktop only while the README
implied it everywhere and the phone ignored it.  Ctrl+F
searched on both ends but the ? sheet listed only /.
Ctrl+V pasted a photo card on desktop only and was not
listed at all.  The sheet hint also claimed Ctrl combos
work while typing, but Ctrl+Z there is text undo.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310446Shortcuts(unittest.TestCase):
    def test_u_undoes_everywhere(self):
        self.assertEqual(f.shortcut_action("u"), "undo")
        self.assertIsNone(f.shortcut_action("U", shift=True))
        self.assertIsNone(f.shortcut_action("u", typing=True))
        self.assertIsNone(f.shortcut_action("u", alt=True))
        js = read("mobile", "app.js")
        self.assertIn('u: "undo"', js)
        desktop = read("flashdrill_app.py")
        self.assertNotIn("Legacy U = undo", desktop)

    def test_sheet_lists_real_keys(self):
        listed = dict(f.KEYBOARD_SHORTCUTS)
        self.assertEqual(listed["undo"], "Ctrl+Z / U")
        self.assertEqual(listed["search"], "/ / Ctrl+F")
        self.assertEqual(listed["paste_photo"], "Ctrl+V")
        self.assertEqual(
            f.shortcut_action("f", ctrl=True), "search")
        js = read("mobile", "app.js")
        for frag in ('["undo", "Ctrl+Z / U"]',
                     '["search", "/ / Ctrl+F"]',
                     '["paste_photo", "Ctrl+V"]'):
            self.assertIn(frag, js)

    def test_paste_photo_outside_text_fields(self):
        self.assertEqual(
            f.shortcut_action("v", ctrl=True), "paste_photo")
        self.assertIsNone(
            f.shortcut_action("v", ctrl=True, typing=True))
        js = read("mobile", "app.js")
        self.assertIn('document.addEventListener("paste"',
                      js)
        self.assertIn("handlePhotoFile(file)", js)
        self.assertIn('action === "paste_photo"', js)
        desktop = read("flashdrill_app.py")
        self.assertIn('action == "paste_photo"', desktop)
        for lang in ("zh", "en"):
            self.assertIn("shortcut_paste_photo",
                          app.STRINGS[lang])

    def test_hint_and_option_plain_words(self):
        for lang in ("zh", "en"):
            hint = app.STRINGS[lang]["shortcuts_hint"]
            self.assertIn("Ctrl+Z", hint)
            self.assertIn("1–4",
                          app.STRINGS[lang]["shortcut_option"])
        js = read("mobile", "app.js")
        self.assertIn("Ctrl+Z 是復原文字", js)
        self.assertIn("Ctrl+Z undoes text there", js)
        self.assertIn("選擇題選項 A–D（或 1–4）", js)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn(f"- **v{version} —", top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("Gemini photo cards", top, name)


if __name__ == "__main__":
    unittest.main()
