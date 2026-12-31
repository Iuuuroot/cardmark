"""v3.10.530: statistics charts re-checked.

Progress under a look-alike card id / Due / LastReviewed /
Right-Wrong-Reps spelling counted as due and answered beside
the chart, yet the forecast bars stayed empty, the mastery
progress bar read unseen, and the report called the card new.
Any spelling counts in the charts too, phone and desktop.
"""
import pathlib
import subprocess
import unittest
from datetime import date

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 31)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310530StatsCharts(unittest.TestCase):
    def setUp(self):
        self.card = f.Card("q", "a")
        self.stats = {self.card.id.upper(): {
            "Due": "2027-01-02", "Right": 9, "Wrong": 1,
            "Reps": 3, "LastReviewed": "2026-12-30"}}

    def test_forecast_alias_id_and_due(self):
        fc = f.due_forecast([self.card], self.stats, 14, TODAY)
        self.assertEqual(fc[2]["due"], 1)
        self.assertEqual(sum(d["due"] for d in fc), 1)

    def test_forecast_suspended_alias_still_excluded(self):
        stats = {self.card.id: {"Due": "2027-01-02",
                                "Suspended": True}}
        fc = f.due_forecast([self.card], stats, 14, TODAY)
        self.assertEqual(sum(d["due"] for d in fc), 0)

    def test_mastery_and_reviewed_alias(self):
        self.assertEqual(
            f.mastery_summary([self.card], self.stats)["mastered"], 1)
        dash = f.dashboard_stats([self.card], self.stats, {}, TODAY)
        self.assertEqual(dash["reviewed_cards"], 1)
        self.assertEqual(
            f.card_accuracy(self.stats[self.card.id.upper()]), 0.9)

    def test_stats_report_alias(self):
        report = f.stats_report([self.card], self.stats, TODAY)
        self.assertIn("Reviewed:       1", report)
        self.assertIn("Mastered:       1", report)
        self.assertIn("Accuracy:       90.0%", report)

    def test_junk_still_junk(self):
        stats = {self.card.id: {"Due": "not-a-day",
                                "LastReviewed": "junk"}}
        fc = f.due_forecast([self.card], stats, 14, TODAY)
        self.assertEqual(sum(d["due"] for d in fc), 0)
        dash = f.dashboard_stats([self.card], stats, {}, TODAY)
        self.assertEqual(dash["reviewed_cards"], 0)

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("aliasStatsIndex(stats || {})", js)
        self.assertEqual(subprocess.run(
            ["node", "--check", "mobile/app.js"], cwd=ROOT,
            capture_output=True).returncode, 0)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
