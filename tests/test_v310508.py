"""Statistics re-checked: every number counts same days.

A day recorded under a look-alike spelling (compact,
datetime, full-width) counted toward the lifetime total
and badges while week bars, heatmap, today's goal and
the home count read zero; recording on such a day split
it and the new review vanished; counts under look-alike
field names read as zero.
"""
import json
import pathlib
import unittest
from datetime import date

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
TODAY = date(2026, 12, 31)
DAILY = {
    "20261231": {"Reviewed": 5, "Correct": 4},
    "２０２６-１２-３０": {"reviewed": 3, "correct": 2},
}


class StatisticsSameDays(unittest.TestCase):
    def test_goal_bars_heatmap_home_agree(self):
        self.assertEqual(
            flashdrill.daily_goal_progress(
                DAILY, 20, TODAY)["today"], 5)
        week = flashdrill.last_n_days(DAILY, 2, TODAY)
        self.assertEqual(
            [(d["reviewed"], d["correct"]) for d in week],
            [(3, 2), (5, 4)])
        heat = flashdrill.heatmap_data(DAILY, 1, TODAY)
        self.assertEqual(heat[-1]["reviewed"], 5)
        self.assertEqual(heat[-2]["reviewed"], 3)
        dash = flashdrill.dashboard_stats([], {}, DAILY, TODAY)
        self.assertEqual(dash["today_reviewed"], 5)
        page = flashdrill.statistics_page_data(
            [], {}, DAILY, 20, TODAY)
        self.assertEqual(page["total_reviewed"], 8)
        self.assertEqual(page["today_reviewed"], 5)
        self.assertEqual(page["week"][-1]["reviewed"], 5)
        self.assertEqual(page["heatmap"][-1]["reviewed"], 5)
        self.assertEqual(page["streak_days"], 2)

    def test_record_folds_into_look_alike_day(self):
        daily = dict(DAILY)
        entry = flashdrill.record_review_day(daily, 3, TODAY)
        self.assertEqual(entry, {"reviewed": 6, "correct": 5})
        self.assertNotIn("20261231", daily)
        self.assertEqual(
            flashdrill._clean_daily(daily)["2026-12-31"],
            {"reviewed": 6, "correct": 5})
        # Other days keep their stored spelling.
        self.assertIn("２０２６-１２-３０", daily)

    def test_count_field_spellings(self):
        self.assertEqual(
            flashdrill._clean_daily(
                {"2026-12-31": {"ｒｅｖｉｅｗｅｄ": 7,
                                "correct": 9}}),
            {"2026-12-31": {"reviewed": 7, "correct": 7}})
        # Spellings of one count keep the stronger number.
        self.assertEqual(
            flashdrill._daily_entry(
                {"2026-12-31": {"reviewed": 2, "Reviewed": 6,
                                "Correct": 5}},
                "2026-12-31"),
            {"reviewed": 6, "correct": 5})

    def test_full_width_day_is_same_day(self):
        self.assertEqual(
            flashdrill._parse_day("２０２６-１２-３１"), TODAY)
        self.assertEqual(
            flashdrill._parse_day("2026-12-31 10:00"), TODAY)
        self.assertEqual(
            flashdrill._parse_day("2026-12-\u200b31"), TODAY)
        self.assertIsNone(flashdrill._parse_day("２０２６-１３-３１"))

    def test_mobile_mirror(self):
        self.assertIn("function dailyCount(entry, name)", JS)
        self.assertIn("cleanDaily(daily)", JS)
        self.assertIn(
            "mobile v3.10.508 statistics tests OK",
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
