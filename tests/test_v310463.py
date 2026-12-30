"""v3.10.463: statistics re-checked — future days do not
count yet, correct never exceeds reviewed.

Future-dated daily entries (another timezone's backup, a
skewed clock) unlocked achievement badges — 1000 future
reviews unlocked every answer badge and a future run
counted as a streak — while total_reviewed already
excluded those days since v3.10.431, so the page read
0 total reviews beside unlocked badges.  A stored day
could also carry correct > reviewed into the week bars
and heatmap (the clamp lived only in backup merge), and
two spellings of one day kept only the higher-reviewed
copy, dropping the other copy's correct count.  The CLI
report claimed 0.0% accuracy with no answers.
"""
import pathlib
import unittest
from datetime import date

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
TODAY = date(2026, 12, 31)
FUTURE = {
    "2027-01-01": {"reviewed": 1000, "correct": 1000},
    "2027-01-02": {"reviewed": 5, "correct": 5},
    "2027-01-03": {"reviewed": 5, "correct": 5},
    "2027-01-04": {"reviewed": 5, "correct": 5},
}


class FutureDaysDoNotCountYet(unittest.TestCase):
    def test_badges_ignore_future_daily(self):
        badges = flashdrill.achievement_badges(
            [], {}, FUTURE, None, TODAY)
        self.assertTrue(all(not b["unlocked"] for b in badges))
        by_kind = {b["kind"]: b["current"] for b in badges}
        self.assertEqual(by_kind["answers"], 0)
        self.assertEqual(by_kind["streak"], 0)
        # The total already read 0 (v3.10.431); now they agree.
        page = flashdrill.statistics_page_data(
            [], {}, FUTURE, today=TODAY)
        self.assertEqual(page["total_reviewed"], 0)
        self.assertFalse(page["has_history"])

    def test_past_and_today_still_count(self):
        daily = {"2026-12-30": {"reviewed": 6, "correct": 6},
                 "2026-12-31": {"reviewed": 6, "correct": 6},
                 **FUTURE}
        badges = flashdrill.achievement_badges(
            [], {}, daily, None, TODAY)
        by_id = {b["id"]: b for b in badges}
        self.assertTrue(by_id["first_steps"]["unlocked"])
        self.assertEqual(by_id["answers_100"]["current"], 12)
        self.assertEqual(by_id["streak_3"]["current"], 2)
        self.assertEqual(
            flashdrill.longest_streak_days(daily, TODAY), 2)
        # Without today the raw longest run is unchanged
        # (callers that pass no clock keep old behaviour).
        self.assertEqual(
            flashdrill.longest_streak_days(daily), 6)


class CorrectNeverExceedsReviewed(unittest.TestCase):
    def test_daily_read_clamps(self):
        daily = {"2026-12-31": {"reviewed": 2, "correct": 99}}
        self.assertEqual(
            flashdrill._daily_entry(daily, "2026-12-31"),
            {"reviewed": 2, "correct": 2})
        week = flashdrill.last_n_days(daily, 1, TODAY)
        self.assertEqual(week[0]["correct"], 2)
        heat = flashdrill.heatmap_data(daily, 1, TODAY)
        self.assertEqual(heat[-1]["correct"], 2)

    def test_two_spellings_keep_stronger_per_field(self):
        clean = flashdrill._clean_daily({
            "2026-12-31": {"reviewed": 5, "correct": 5},
            "20261231": {"reviewed": 6, "correct": 0}})
        self.assertEqual(clean["2026-12-31"],
                         {"reviewed": 6, "correct": 5})
        clean = flashdrill._clean_daily({
            "20261231": {"reviewed": 6, "correct": 0},
            "2026-12-31": {"reviewed": 5, "correct": 5}})
        self.assertEqual(clean["2026-12-31"],
                         {"reviewed": 6, "correct": 5})


class CliReportPlain(unittest.TestCase):
    def test_no_answers_is_a_dash_not_zero_percent(self):
        card = flashdrill.Card("q", "a")
        report = flashdrill.stats_report([card], {}, today=TODAY)
        self.assertIn("Accuracy:       —", report)
        self.assertNotIn("0.0%", report)
        report = flashdrill.stats_report(
            [card], {card.id: {"right": 3, "wrong": 1}},
            today=TODAY)
        self.assertIn("75.0%", report)


class MobileMirror(unittest.TestCase):
    def test_mobile_mirror(self):
        self.assertIn("longestStreakDays(daily, today)", JS)
        self.assertIn("normalized > todayKey", JS)
        self.assertIn("Math.min(reviewed,", JS)
        self.assertIn("per-field stronger counts", JS)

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
