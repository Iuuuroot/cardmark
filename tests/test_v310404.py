"""v3.10.404: reminders / daily goal, plain and not nagging.

An empty or mistyped daily goal silently became 20 (or
clamped) and closed the dialog on both platforms; now the
dialog stays open with a plain message and the current
goal is unchanged.  Reminder copy drops streak guilt and
"behind" scolding; the switch says once a day at most.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310404GoalReminder(unittest.TestCase):
    def test_goal_input_problem(self):
        self.assertEqual(f.daily_goal_input_problem(""), "empty")
        self.assertEqual(f.daily_goal_input_problem("  "), "empty")
        self.assertEqual(f.daily_goal_input_problem(None), "empty")
        self.assertEqual(f.daily_goal_input_problem("abc"), "invalid")
        self.assertEqual(f.daily_goal_input_problem("20.5"), "invalid")
        self.assertEqual(f.daily_goal_input_problem("020"), "invalid")
        self.assertEqual(f.daily_goal_input_problem(True), "invalid")
        self.assertEqual(f.daily_goal_input_problem("0"), "range")
        self.assertEqual(f.daily_goal_input_problem("501"), "range")
        self.assertIsNone(f.daily_goal_input_problem("1"))
        self.assertIsNone(f.daily_goal_input_problem(" 20 "))
        self.assertIsNone(f.daily_goal_input_problem("500"))
        # Healing of stored data is unchanged.
        self.assertEqual(f.clean_daily_goal(""), 20)
        self.assertEqual(f.clean_daily_goal(9999), 500)

    def test_both_platforms_guard_and_plain_copy(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        self.assertIn("function goalInputProblem(", js)
        self.assertIn("goalInputProblem,", js)
        self.assertIn('if (goalInputProblem($("goal-input").value))', js)
        self.assertIn("daily_goal_input_problem(entry.get())", app)
        for needle in (
                "每日目標還沒填好 — 請填 1 到 500 的整數",
                "每天想複習幾張就填幾張（1–500）",
                "提醒（開啟 App 時提示，一天最多一次）",
                "照自己的步調來就好",
                "今天有空的話，複習幾張就好",
                "enter a whole number from 1 to 500",
                "at most once a day",
                "At your own pace"):
            self.assertIn(needle, js)
            self.assertIn(needle, app)
        for text in (js, app):
            self.assertNotIn("別讓連續紀錄中斷", text)
            self.assertNotIn("Keep it alive", text)
            self.assertNotIn("學習計畫落後了", text)
        self.assertIn('data-i18n="dailyGoalHint"',
                      read("mobile", "index.html"))

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v, read("package.json"))
        self.assertIn('version = "%s"' % v, read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v, read("mobile", "sw.js"))
        self.assertIn('app_version: "%s"' % v,
                      read("mobile", "app.js"))
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn("- **v%s —" % v, top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("Gemini photo cards", top, name)


if __name__ == "__main__":
    unittest.main()
