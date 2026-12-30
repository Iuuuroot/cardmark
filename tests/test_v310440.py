"""v3.10.440: reminders/goals in plain words, no pressure.

Reminder lines said "0 cards left in today's plan" whenever
today's target was zero (quotas switched off, nothing due):
streak/due/behind copy embedded a remaining count that could
be 0, a passed target date reused the behind copy with
negative days ("-3 days left") and toasted daily, and quotas
the user switched off (0 new / 0 reviews) were still nagged
about due/new cards.  The resting line also claimed nothing
was due when reviews were merely switched off.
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


def seen(deck, due):
    return {c.id: {"right": 1, "wrong": 0, "reps": 1,
                   "due": due} for c in deck}


class V310440Reminders(unittest.TestCase):
    def test_passed_target_gets_gentle_code_not_negative_days(self):
        info = f.study_plan_forecast(
            cards(5), {}, {TODAY.isoformat(): {"reviewed": 1}},
            {"target_date": "2026-12-28", "daily_new": 10,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(info["status"], "past")
        self.assertEqual(info["reminder"]["code"], "past")
        for src in (read("mobile", "app.js"),
                    read("flashdrill_app.py")):
            self.assertNotIn("目標剩 {days}", src)
            self.assertNotIn("days to the target", src)
            self.assertIn("目標日期過了也沒關係", src)
        # Past is shown on the plan card, never in the daily
        # toast list on either platform.
        js = read("mobile", "app.js")
        self.assertIn('past: "reminderPast"', js)
        # v3.10.502: the toast-code list is named once per
        # platform (PLAN_REMINDER_TOAST_CODES).
        self.assertIn(
            '["streak_risk", "behind", "due_today"]', js)
        core = read("flashdrill.py")
        self.assertIn(
            '("streak_risk", "behind",', core)
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill.plan_reminder_due(", app)

    def test_zero_remaining_and_off_quotas_not_nagged(self):
        yesterday = (TODAY - timedelta(days=1)).isoformat()
        # Behind overall, but today's quotas are switched off:
        # no "0 cards left" behind line, no toast code.
        info = f.study_plan_forecast(
            cards(5), {}, {TODAY.isoformat(): {"reviewed": 1}},
            {"target_date": "2027-01-10", "daily_new": 0,
             "daily_review": 0}, today=TODAY)
        self.assertEqual(info["status"], "behind")
        self.assertEqual(info["today_remaining"], 0)
        self.assertEqual(info["reminder"]["code"], "rest")
        # Due cards exist but reviews are switched off.
        deck = cards(5)
        info = f.study_plan_forecast(
            deck, seen(deck, TODAY.isoformat()), {},
            {"target_date": "", "daily_new": 10,
             "daily_review": 0}, today=TODAY)
        self.assertEqual(info["due_today"], 5)
        self.assertEqual(info["reminder"]["code"], "rest")
        # Unseen cards exist but new cards are switched off.
        info = f.study_plan_forecast(
            cards(5), {}, {},
            {"target_date": "", "daily_new": 0,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(info["reminder"]["code"], "rest")
        # Streak line carries no plan count any more.
        info = f.study_plan_forecast(
            cards(5), {}, {yesterday: {"reviewed": 3}},
            {"target_date": "2027-01-10", "daily_new": 0,
             "daily_review": 0}, today=TODAY)
        self.assertEqual(info["reminder"]["code"], "streak_risk")
        for src in (read("mobile", "app.js"),
                    read("flashdrill_app.py")):
            self.assertNotIn(
                "複習幾張就好（今日計畫還差", src)
            self.assertNotIn("今天有 {due} 張要複習，今日計畫",
                             src)
            self.assertIn("今天照自己的步調來就好", src)

    def test_normal_reminders_still_fire(self):
        deck = cards(5)
        info = f.study_plan_forecast(
            deck, seen(deck, TODAY.isoformat()), {},
            {"target_date": "", "daily_new": 10,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(info["reminder"]["code"], "due_today")
        info = f.study_plan_forecast(
            cards(100), {}, {},
            {"target_date": "2027-01-02", "daily_new": 2,
             "daily_review": 5}, today=TODAY)
        self.assertEqual(info["reminder"]["code"], "behind")
        self.assertGreater(info["reminder"]["remaining"], 0)
        info = f.study_plan_forecast(
            cards(5), {}, {},
            {"target_date": "", "daily_new": 10,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(info["reminder"]["code"], "start_new")
        self.assertGreater(info["reminder"]["remaining"], 0)

    def test_goal_line_no_pressure_both_platforms(self):
        for src in (read("mobile", "app.js"),
                    read("flashdrill_app.py")):
            self.assertIn("還差 {count} 張就到今天的目標，不用急",
                          src)
            self.assertNotIn("張達標", src)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
