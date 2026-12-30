"""Settings re-checked: a look-alike setting is the same.

Only exact spellings were read, so Theme / Language /
DailyGoal / SchedulerAlgorithm (or full-width keys)
restored with every choice reset to its default, and
look-alike values ("Night", "EN", "zh-TW", full-width
FSRS) healed to defaults too.
"""
import json
import pathlib
import unittest

import flashdrill
import flashdrill_app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class SettingsSameSpelling(unittest.TestCase):
    def test_desktop_alias_keys_restore(self):
        cleaned = flashdrill_app.clean_settings({
            "Theme": "night", "Language": "en",
            "DailyGoal": 30, "SchedulerAlgorithm": "fsrs",
            "FsrsRetention": 0.85, "ReduceMotion": True,
            "ｆｓｒｓ＿ｓｃａｌｅ": 1.5})
        self.assertEqual(cleaned["theme"], "night")
        self.assertEqual(cleaned["language"], "en")
        self.assertEqual(cleaned["daily_goal"], 30)
        self.assertEqual(
            cleaned["scheduler_algorithm"], "fsrs")
        self.assertEqual(cleaned["fsrs_retention"], 0.85)
        self.assertEqual(cleaned["fsrs_scale"], 1.5)
        self.assertTrue(cleaned["reduce_motion"])
        # Twins dropped, not left to resurrect.
        self.assertNotIn("Theme", cleaned)
        self.assertNotIn("DailyGoal", cleaned)

    def test_look_alike_values(self):
        cleaned = flashdrill_app.clean_settings({
            "theme": "Night", "language": "EN",
            "themeLight": "Sakura",
            "scheduler_algorithm": "ＦＳＲＳ"})
        self.assertEqual(cleaned["theme"], "night")
        self.assertEqual(cleaned["theme_light"], "sakura")
        self.assertEqual(cleaned["language"], "en")
        self.assertEqual(
            cleaned["scheduler_algorithm"], "fsrs")
        self.assertEqual(
            flashdrill.clean_language("zh-TW"), "zh")
        self.assertEqual(
            flashdrill.clean_language("ｅｎ"), "en")
        self.assertIsNone(flashdrill.clean_language("xx"))
        self.assertEqual(
            flashdrill_app.normalize_theme("ｎｉｇｈｔ"),
            "night")
        # Junk still heals to the default.
        junk = flashdrill_app.clean_settings(
            {"theme": "junk", "language": "xx"})
        self.assertEqual(junk["theme"], "light")
        self.assertEqual(junk["language"], "zh")

    def test_canonical_wins_and_unknown_survives(self):
        out = flashdrill.canonical_settings({
            "theme": "night", "Theme": "light",
            "lang": "en", "future_key": 1,
            "matchBest6": 25, "match_best_12": 40})
        self.assertEqual(out["theme"], "night")
        self.assertNotIn("Theme", out)
        self.assertEqual(out["language"], "en")
        self.assertEqual(out["future_key"], 1)
        self.assertEqual(out["match_best_6"], 25)
        self.assertEqual(out["match_best_12"], 40)

    def test_backup_settings_canonical(self):
        backup = flashdrill.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {}, "daily": {}, "decks": [],
            "settings": {"Theme": "Night", "Language": "EN",
                         "DailyGoal": 30,
                         "SchedulerAlgorithm": "ＦＳＲＳ",
                         "Folders": [], "DeckCovers": {}}})
        settings = backup["settings"]
        self.assertEqual(settings["theme"], "Night")
        self.assertEqual(settings["language"], "EN")
        self.assertEqual(settings["daily_goal"], 30)
        self.assertIn("folders", settings)
        self.assertIn("deck_covers", settings)
        self.assertNotIn("Theme", settings)
        summary = flashdrill.backup_summary(backup)
        self.assertEqual(summary["folders"], 0)
        # Desktop clean of the same settings keeps choices.
        cleaned = flashdrill_app.clean_settings(settings)
        self.assertEqual(cleaned["theme"], "night")
        self.assertEqual(cleaned["language"], "en")
        self.assertEqual(
            cleaned["scheduler_algorithm"], "fsrs")

    def test_match_best_object_alias(self):
        cleaned = flashdrill_app.clean_settings(
            {"match_best": {"MatchBest６": 25}})
        self.assertEqual(cleaned["match_best_6"], 25)

    def test_mobile_mirror(self):
        self.assertIn("function canonicalSettings(settings)", JS)
        self.assertIn("function cleanLanguage(v)", JS)
        self.assertIn("canonicalSettings(rawSettings)", JS)
        self.assertIn(
            "mobile v3.10.509 settings tests OK",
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
