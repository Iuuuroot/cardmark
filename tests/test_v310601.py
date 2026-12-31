"""v3.10.601: backup re-checked, the plan reminder
switch and its once-a-day stamp ride in the backup
(plain words).

The phone's notify switch and last-reminded day were
never written into a phone backup, so restore turned
notifications back off and the reminder fired again
the same day.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class BackupPlanNotifyTest(unittest.TestCase):
    def test_alias_spellings_canonicalise(self):
        for key in ("planNotify", "plan_notify", "通知提醒",
                    "開啟 App 時通知提醒"):
            out = f.canonical_settings({key: True})
            self.assertEqual(out.get("plan_notify"), True, key)
            self.assertNotIn(key, out) if key != "plan_notify" \
                else None

    def test_junk_canonical_does_not_block_twin(self):
        out = f.canonical_settings(
            {"plan_notify": "junk", "通知提醒": True})
        self.assertEqual(out["plan_notify"], True)

    def test_make_and_parse_carry_switch_and_stamp(self):
        backup = f.make_backup({}, {}, {
            "planNotify": True,
            "plan_reminded_date": "20261231"})
        self.assertEqual(backup["settings"]["plan_notify"],
                         True)
        self.assertEqual(
            backup["settings"]["plan_reminded_date"],
            "2026-12-31")
        parsed = f.parse_backup(backup)
        self.assertEqual(parsed["settings"]["plan_notify"],
                         True)
        self.assertEqual(
            parsed["settings"]["plan_reminded_date"],
            "2026-12-31")

    def test_desktop_clean_settings_heals_switch(self):
        self.assertEqual(app.clean_settings(
            {"plan_notify": "開啟"})["plan_notify"], True)
        self.assertEqual(app.clean_settings(
            {"plan_notify": "關閉"})["plan_notify"], False)

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("plan_notify: reminderSwitchValue(", js)
        self.assertIn("state.planNotify = settings.plan_notify",
                      js)
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.601 backup tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertIn(f'app_version: "{version}"',
                      read("mobile", "app.js"))


if __name__ == "__main__":
    unittest.main()
