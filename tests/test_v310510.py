"""Themes re-checked: the name on screen is the same theme.

A theme written the way the picker shows it (櫻吹雪粉 /
Sakura Pink / 夜晚, or "dark" / 深色) healed back to light
or dropped on restore, un-choosing the pick.
"""
import json
import pathlib
import unittest

import flashdrill
import flashdrill_app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()


class ThemeDisplayedName(unittest.TestCase):
    def test_every_label_is_its_theme(self):
        for tid, (zh, en) in \
                flashdrill_app.THEME_LABELS.items():
            self.assertEqual(
                flashdrill_app.normalize_theme(zh), tid)
            self.assertEqual(
                flashdrill_app.normalize_theme(en), tid)
            self.assertEqual(
                flashdrill_app.theme_id_or_none(zh), tid)

    def test_plain_words_and_junk(self):
        self.assertEqual(
            flashdrill_app.normalize_theme("dark"), "night")
        self.assertEqual(
            flashdrill_app.normalize_theme("深色"), "night")
        self.assertEqual(
            flashdrill_app.normalize_theme("sakura-pink"),
            "sakura")
        self.assertIsNone(
            flashdrill_app.theme_id_or_none("junk"))
        self.assertIsNone(
            flashdrill_app.theme_id_or_none(42))
        self.assertEqual(
            flashdrill_app.normalize_theme("junk"), "light")

    def test_clean_settings_and_memory(self):
        cleaned = flashdrill_app.clean_settings({
            "theme": "櫻吹雪粉", "theme_light": "宇治抹茶",
            "theme_dark": "極光午夜"})
        self.assertEqual(cleaned["theme"], "sakura")
        self.assertEqual(cleaned["theme_light"], "matcha")
        self.assertEqual(cleaned["theme_dark"], "aurora")
        mem = flashdrill_app.clean_theme_memory({
            "theme": "dark", "theme_light": "Sakura Pink"})
        self.assertEqual(mem["theme"], "night")
        self.assertEqual(mem["theme_light"], "sakura")
        # Wrong-side label still heals from the current pick.
        mem = flashdrill_app.clean_theme_memory({
            "theme": "sakura", "theme_dark": "櫻吹雪粉"})
        self.assertEqual(mem["theme_dark"], "night")

    def test_mobile_mirror_and_first_paint(self):
        self.assertIn("function themeIdOrNull(v)", JS)
        self.assertIn("themeIdOrNull(settings.theme)", JS)
        self.assertIn("themeAliases", HTML)
        self.assertIn('"櫻吹雪粉": "sakura"', HTML)
        self.assertIn(
            "mobile v3.10.510 theme tests OK",
            (ROOT / "tests/test_mobile.mjs").read_text())

    def test_version_consistent(self):
        version = flashdrill.__version__
        pkg = json.loads((ROOT / "package.json").read_text())
        self.assertEqual(pkg["version"], version)
        self.assertIn(f'version = "{version}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{version}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(
            JS.count(f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = (ROOT / ".github/workflows" / wf).read_text()
            self.assertIn(f"v{version} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
