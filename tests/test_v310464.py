"""v3.10.464: settings re-checked — a stale form or a
missing/corrupt field must not overwrite current settings.

The mobile goal sheet only guarded the daily goal: when
another tab changed the goal while the sheet was open,
saving closed it and silently dropped a scheduler pick
made in the sheet, while an untouched scheduler/retention
reverted the other tab's newer values — and saving
untouched rounded a stored 90.5% retention to the 91%
the box displays (desktop dialog too).  On desktop,
restoring a backup with a junk language/theme healed to
zh/light and overwrote the local setup, and an old backup
with no language at all flipped an English UI to Chinese
because the cleaned default was adopted unguarded.  Stored
boolean settings also healed by truthiness on the phone:
shuffle:"false" turned shuffle on, haptics:0 stayed on.
"""
import pathlib
import unittest

import flashdrill
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class DesktopSettingsHeal(unittest.TestCase):
    def test_reduce_motion_string_spellings(self):
        self.assertIs(app.clean_settings(
            {"reduce_motion": "true"})["reduce_motion"], True)
        self.assertIs(app.clean_settings(
            {"reduce_motion": "false"})["reduce_motion"], False)
        self.assertIs(app.clean_settings(
            {"reduce_motion": 1})["reduce_motion"], True)
        self.assertIs(app.clean_settings(
            {})["reduce_motion"], False)


class DesktopRestoreGuards(unittest.TestCase):
    def test_corrupt_appearance_fields_dropped(self):
        # The adoption guard drops junk language/theme/
        # theme sides/reduce-motion from `present`, like the
        # scheduler/goal guard from v3.10.384.
        for needle in (
                'present.discard("language")',
                'present.discard("theme")',
                'present.discard("theme_light")',
                'present.discard("theme_dark")',
                'present.discard("reduce_motion")'):
            self.assertIn(needle, APP)

    def test_language_adopted_only_when_present(self):
        self.assertIn('if "language" in present', APP)
        self.assertNotIn(
            'if isinstance(settings.get("language"), str)', APP)

    def test_goal_dialog_field_level_save(self):
        self.assertIn("goal_snapshot", APP)
        self.assertIn(
            'typed_goal != goal_snapshot["daily_goal"]', APP)
        self.assertIn(
            'typed_percent != goal_snapshot["retention_percent"]',
            APP)


class MobileMirror(unittest.TestCase):
    def test_mobile_mirror(self):
        self.assertIn("function goalSheetMerge(base, draft, current)",
                      JS)
        self.assertIn("goalSheetMerge(goalBase,", JS)
        self.assertIn("state.shuffle = cleanBool(src.shuffle)", JS)
        # v3.10.509: alias keys canonicalise into src.
        # v3.10.527: 開啟/enabled read as on too.
        self.assertIn(
            "state.planNotify = "
            "reminderSwitchValue(src.planNotify)",
                      JS)
        self.assertIn("!themeInfo(settings.theme_light).dark", JS)
        self.assertIn("themeInfo(settings.theme_dark).dark", JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f"cardmark-v{flashdrill.__version__}",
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
