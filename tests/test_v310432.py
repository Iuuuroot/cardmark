"""v3.10.432: settings in plain words, typed input checked.

Clearing "how much to remember" healed back to 90 and
typing 10/999 clamped to 80/97 while the sheet closed as
if saved as typed; clearing a study-plan daily amount
healed back to the 10/50 defaults and over-cap amounts
clamped the same way, phone and desktop.  The sheet now
stays open with a plain message, current setting
unchanged, like the daily goal (v3.10.404).  Labels say
the range and the sensible default up front.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310432Settings(unittest.TestCase):
    def test_retention_input_problem(self):
        self.assertEqual(f.retention_input_problem(""), "empty")
        self.assertEqual(f.retention_input_problem("  "), "empty")
        self.assertEqual(f.retention_input_problem(None), "empty")
        self.assertEqual(
            f.retention_input_problem("abc"), "invalid")
        self.assertEqual(
            f.retention_input_problem("90.5"), "invalid")
        self.assertEqual(
            f.retention_input_problem("090"), "invalid")
        self.assertEqual(
            f.retention_input_problem(True), "invalid")
        self.assertEqual(f.retention_input_problem("10"), "range")
        self.assertEqual(f.retention_input_problem("79"), "range")
        self.assertEqual(f.retention_input_problem("98"), "range")
        self.assertEqual(f.retention_input_problem("999"), "range")
        self.assertIsNone(f.retention_input_problem("80"))
        self.assertIsNone(f.retention_input_problem(" 90 "))
        self.assertIsNone(f.retention_input_problem("97"))
        # Healing of stored data is unchanged.
        self.assertEqual(f.clean_retention(""), 0.90)
        self.assertEqual(f.clean_retention("10"), 0.80)
        self.assertEqual(f.clean_retention("999"), 0.97)

    def test_plan_quota_input_problem(self):
        self.assertEqual(
            f.plan_quota_input_problem("", 500), "empty")
        self.assertEqual(
            f.plan_quota_input_problem(None, 1000), "empty")
        self.assertEqual(
            f.plan_quota_input_problem("abc", 500), "invalid")
        self.assertEqual(
            f.plan_quota_input_problem("1.5", 500), "invalid")
        self.assertEqual(
            f.plan_quota_input_problem("-1", 500), "range")
        self.assertEqual(
            f.plan_quota_input_problem("501", 500), "range")
        self.assertEqual(
            f.plan_quota_input_problem("1001", 1000), "range")
        # 0 is a real plan (no new cards), not an error.
        self.assertIsNone(f.plan_quota_input_problem("0", 500))
        self.assertIsNone(f.plan_quota_input_problem("500", 500))
        self.assertIsNone(
            f.plan_quota_input_problem("1000", 1000))
        # Healing of stored data is unchanged.
        plan = f.clean_study_plan(
            {"daily_new": "", "daily_review": 9999})
        self.assertEqual(plan["daily_new"], 10)
        self.assertEqual(plan["daily_review"], 1000)

    def test_daily_goal_still_checked(self):
        self.assertEqual(f.daily_goal_input_problem(""), "empty")
        self.assertEqual(
            f.daily_goal_input_problem("020"), "invalid")
        self.assertEqual(f.daily_goal_input_problem("0"), "range")
        self.assertIsNone(f.daily_goal_input_problem("20"))

    def test_both_platforms_guard_and_plain_copy(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        html = read("mobile", "index.html")
        self.assertIn("function retentionInputProblem(", js)
        self.assertIn("retentionInputProblem,", js)
        self.assertIn("function planQuotaInputProblem(", js)
        self.assertIn("planQuotaInputProblem,", js)
        self.assertIn(
            'schedulerDraft === "fsrs" &&', js)
        self.assertIn(
            'retentionInputProblem(\n          '
            '$("scheduler-retention").value)', js)
        self.assertIn('toast(t("retentionBad"))', js)
        self.assertIn(
            'planQuotaInputProblem($(id).value, cap)', js)
        self.assertIn('toast(t("planQuotaBad"))', js)
        self.assertIn(
            "flashdrill.retention_input_problem(", app)
        self.assertIn(
            "flashdrill.plan_quota_input_problem(", app)
        for needle in (
                "想記住多少（80–97%，90 是一般建議）"
                "— 越高複習越勤",
                "「想記住多少」還沒填好 — 請填 80 到 97 "
                "的整數（90 是一般建議），原本的設定沒有改。",
                "每日新卡（張，0–500）",
                "每日複習（張，0–1000）",
                "每日張數還沒填好 — 新卡請填 0 到 500、"
                "複習請填 0 到 1000 的整數，"
                "原本的計畫沒有改。",
                "How much you want to remember "
                "(80-97%, 90 is a good default)",
                "enter a whole number from 80 to 97 "
                "(90 is a good default)",
                "New cards per day (0-500)",
                "Reviews per day (0-1000)",
                "new cards 0 to 500, reviews 0 to 1000"):
            self.assertIn(needle, js)
            self.assertIn(needle, app)
        for needle in ("想記住多少（80–97%，90 是一般建議）",
                       "每日新卡（張，0–500）",
                       "每日複習（張，0–1000）"):
            self.assertIn(needle, html)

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
