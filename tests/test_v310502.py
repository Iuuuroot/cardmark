"""v3.10.502: reminders re-checked, off stays off, once a day.

The reminder switch read only the exact "reminder" key, so
a plan with it off under Reminder / full-width / remind /
notify / 提醒 healed to the missing-key default (on).  The
once-a-day stamp compared exact strings, so today written
compact / with a time / full-width / as a number fired
again the same day.  And the dashboard re-renders under
sheets and during an assessment, so the toast fired over
the exam, expired unseen, and the day was stamped anyway.
"""
import pathlib
import unittest
from datetime import date

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 31)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310502Reminders(unittest.TestCase):
    def test_off_under_any_spelling_stays_off(self):
        for key in ("reminder", "Reminder", " REMINDER ",
                    "ｒｅｍｉｎｄｅｒ", "remind", "notify",
                    "提醒", "rem\u200binder"):
            plan = f.clean_study_plan(
                {"daily_new": 5, key: False})
            self.assertFalse(plan["reminder"], key)
            plan = f.clean_study_plan(
                {"daily_new": 5, key: "off"})
            self.assertFalse(plan["reminder"], key)
        # On spellings and missing still default on.
        for raw in ({"daily_new": 5},
                    {"daily_new": 5, "remind": True},
                    {"daily_new": 5, "提醒": "on"}):
            self.assertTrue(
                f.clean_study_plan(raw)["reminder"], raw)
        # Canonical spelling wins over an alias; an explicit
        # off twin of the same spelling stays off.
        self.assertTrue(f.clean_study_plan(
            {"daily_new": 5, "reminder": True,
             "notify": False})["reminder"])
        self.assertFalse(f.clean_study_plan(
            {"daily_new": 5, "reminder": True,
             "Reminder": False})["reminder"])

    def test_look_alike_stamp_is_the_same_day(self):
        for stamp in ("2026-12-31", "20261231", 20261231,
                      "2026-12-31T10:00:00",
                      "２０２６-１２-３１",
                      "２０２６－１２－３１", " 2026-12-31 "):
            self.assertEqual(
                f.clean_reminded_day(stamp), "2026-12-31",
                repr(stamp))
        for junk in ("", None, True, "junk", "2026-02-31",
                     [], {}):
            self.assertEqual(f.clean_reminded_day(junk), "",
                             repr(junk))

    def test_reminder_due_once_a_day(self):
        plan = {"daily_new": 5, "reminder": True}
        self.assertTrue(f.plan_reminder_due(
            plan, "due_today", "2026-12-30", TODAY))
        self.assertTrue(f.plan_reminder_due(
            plan, "streak_risk", "", TODAY))
        # Already reminded today, however it was written.
        for stamp in ("2026-12-31", "20261231", 20261231):
            self.assertFalse(f.plan_reminder_due(
                plan, "behind", stamp, TODAY), repr(stamp))
        # Off (any spelling) and non-toast codes never fire.
        self.assertFalse(f.plan_reminder_due(
            {"daily_new": 5, "notify": False},
            "due_today", "", TODAY))
        for code in ("past", "today_done", "plan_done",
                     "start_new", "rest", None):
            self.assertFalse(f.plan_reminder_due(
                plan, code, "", TODAY), code)
        self.assertFalse(f.plan_reminder_due(
            None, "due_today", "", TODAY))

    def test_mobile_and_desktop_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function planReminderValue(raw)", js)
        self.assertIn("function cleanRemindedDay(value)", js)
        self.assertIn("function planReminderDue(plan, code", js)
        self.assertIn("reminder: planReminderValue(raw),", js)
        # v3.10.527: the stamp heal reads every name for it
        # (stampFolds), not three exact spellings.
        self.assertIn("stampFolds", js)
        self.assertIn("cleanRemindedDay(src[key])", js)
        # Deferred unstamped while covered / in assessment.
        self.assertIn(
            "if (document.hidden || anySheetOpen() ||", js)
        self.assertIn("currentAssessmentLock().locked", js)
        self.assertIn('tag: "cardmark-plan-" + today', js)
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill.clean_reminded_day(", app)
        self.assertIn("flashdrill.plan_reminder_due(", app)
        self.assertIn("if self._assessment_active():", app)
        self.assertIn("flashdrill._plan_reminder(plan)", app)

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
