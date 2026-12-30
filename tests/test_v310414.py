"""v3.10.414: light/night toggle remembers colour themes."""
import pathlib
import unittest

import flashdrill
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ThemeMemory(unittest.TestCase):
    def test_toggle_returns_to_remembered_pick(self):
        toggle = app.toggle_theme_choice
        self.assertEqual(
            toggle({"theme": "sakura"}),
            {"theme": "night", "theme_light": "sakura",
             "theme_dark": "night"})
        self.assertEqual(
            toggle({"theme": "night", "theme_light": "sakura",
                    "theme_dark": "ocean"}),
            {"theme": "sakura", "theme_light": "sakura",
             "theme_dark": "ocean"})
        self.assertEqual(
            toggle({"theme": "ocean", "theme_light": "rose",
                    "theme_dark": "ocean"})["theme"], "rose")

    def test_junk_and_wrong_side_memories_heal(self):
        self.assertEqual(
            app.clean_theme_memory(
                {"theme": "ocean", "theme_light": "night",
                 "theme_dark": "junk"}),
            {"theme": "ocean", "theme_light": "light",
             "theme_dark": "ocean"})
        self.assertEqual(app.clean_theme_side("sakura", True),
                         "night")
        self.assertEqual(app.clean_theme_side("ocean", True),
                         "ocean")
        cleaned = app.clean_settings({"theme": "rose"})
        self.assertEqual(cleaned["theme_light"], "rose")
        self.assertEqual(cleaned["theme_dark"], "night")

    def test_mobile_memory_crossfade_and_backup(self):
        self.assertIn("function toggleThemeChoice", JS)
        self.assertIn("Object.assign(state, toggleThemeChoice(state))",
                      JS)
        # Picker picks crossfade like the main button, and
        # remember their side; re-tapping current is a no-op.
        self.assertIn("beginThemeSwitch();\n        state.theme = th.id;",
                      JS)
        self.assertIn("state.themeDark = th.id", JS)
        self.assertIn("theme_light: cleanThemeSide", JS)
        self.assertIn("theme_dark: cleanThemeSide", JS)

    def test_desktop_memory_and_backup(self):
        self.assertIn("def toggle_theme_choice", APP)
        self.assertIn('"theme_light", "theme_dark"', APP)
        self.assertIn("self.settings[\"theme_light\"]", APP)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
