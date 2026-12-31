"""v3.10.527: reminders re-checked, off stays off, once a day.

The switch under its other names (reminders / notification /
daily_reminder / reminder_enabled / 提醒開關 / 每日提醒) with
the switch off healed back on, and a value written the way
it reads (開啟 / enabled / ✓) healed off.  The once-a-day
stamp under reminded_date / last_reminded / 提醒日期 was an
unknown key beside the one name read, a stamp of tomorrow
(clock went back) fired again, and quotas switched off or a
passed target still toasted the streak line every day.
"""
import pathlib
import unittest
from datetime import date, timedelta

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 31)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def cards(n):
    return [f.Card(f"q{i}", f"a{i}") for i in range(n)]


class V310527Reminders(unittest.TestCase):
    def test_off_under_any_name_stays_off(self):
        for key in ("reminders", "notification",
                    "notifications", "daily_reminder",
                    "dailyReminder", "reminder_enabled",
                    "reminderEnabled", "提醒開關", "每日提醒",
                    " Daily-Reminder "):
            plan = f.clean_study_plan(
                {"daily_new": 5, key: False})
            self.assertFalse(plan["reminder"], key)
        # Canonical spelling still wins over an alias.
        self.assertTrue(f.clean_study_plan(
            {"daily_new": 5, "reminder": True,
             "notification": False})["reminder"])

    def test_value_written_the_way_it_reads(self):
        for value in ("開啟", "開", "啟用", "是", "✓",
                      "enabled", "enable", "Ｅｎａｂｌｅｄ"):
            plan = f.clean_study_plan(
                {"daily_new": 5, "reminder": value})
            self.assertTrue(plan["reminder"], value)
        for value in ("關閉", "關", "停用", "否", "✗",
                      "disabled", "disable", "junk", ""):
            plan = f.clean_study_plan(
                {"daily_new": 5, "reminder": value})
            self.assertFalse(plan["reminder"], value)

    def test_stamp_under_any_name_is_the_same_stamp(self):
        for key in ("reminded_date", "remindedDate",
                    "last_reminded", "lastRemindedDate",
                    "提醒日期", "上次提醒", "PlanRemindedDate"):
            out = f.canonical_settings({key: "20261231"})
            self.assertEqual(
                out.get("plan_reminded_date"), "2026-12-31",
                key)
            self.assertNotIn(key, out, key)
        # Twins keep the latest valid day; a junk canonical
        # stamp does not hide a good alias stamp.
        out = f.canonical_settings(
            {"plan_reminded_date": "junk",
             "reminded_date": "2026-12-31"})
        self.assertEqual(out["plan_reminded_date"],
                         "2026-12-31")
        out = f.canonical_settings(
            {"plan_reminded_date": "2026-12-30",
             "提醒日期": "2026-12-31"})
        self.assertEqual(out["plan_reminded_date"],
                         "2026-12-31")

    def test_clock_back_does_not_refire(self):
        plan = {"daily_new": 5, "reminder": True}
        tomorrow = (TODAY + timedelta(days=1)).isoformat()
        self.assertFalse(f.plan_reminder_due(
            plan, "due_today", tomorrow, TODAY))
        # Far-future junk heals: fire and restamp today.
        self.assertTrue(f.plan_reminder_due(
            plan, "due_today", "2027-06-01", TODAY))
        self.assertTrue(f.plan_reminder_due(
            plan, "due_today", "2026-12-30", TODAY))

    def test_mobile_and_desktop_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function reminderSwitchValue(value)",
                      js)
        self.assertIn('"dailyreminder"', js)
        self.assertIn('"提醒開關"', js)
        self.assertIn(
            "const on = reminderSwitchValue(raw[key]);", js)
        self.assertIn(
            "state.planNotify = "
            "reminderSwitchValue(src.planNotify);", js)
        self.assertIn('"remindeddate"', js)
        app = read("flashdrill_app.py")
        self.assertIn('"last_reminded"', app)
        self.assertIn('"提醒日期"', app)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            first = [line for line in notes.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{v}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
