"""v3.5.1: dedicated Statistics page + custom deck sheet.

The 12-week heatmap moved off the home dashboard onto its own
Statistics page (today's date, daily-goal percent ring, streak,
totals, accuracy, due, heatmap with legend, 7-day bars) on both
desktop and mobile.  Mobile deck picking is a custom bottom sheet
(no native <select> popup) and control text is never clipped.
"""
import unittest
from datetime import date
from pathlib import Path

import flashdrill
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class StatisticsPageDataTests(unittest.TestCase):
    def test_page_data_numbers(self):
        cards, _issues = flashdrill.parse_text(
            "Q: one\nA: 1\n\nQ: two\nA: 2\n")
        stats = {cards[0].id: {"right": 3, "wrong": 1,
                               "due": "2026-12-26",
                               "last_reviewed": "2026-12-25"}}
        daily = {"2026-12-24": {"reviewed": 5, "correct": 4},
                 "2026-12-25": {"reviewed": 8, "correct": 6},
                 "2026-12-26": {"reviewed": 14, "correct": 12}}
        data = flashdrill.statistics_page_data(
            cards, stats, daily, goal=20, today=date(2026, 12, 26))
        self.assertEqual((data["month"], data["day"]), (12, 26))
        self.assertEqual(data["weekday"], 5)  # Saturday
        self.assertEqual(data["today_reviewed"], 14)
        self.assertEqual(data["goal_percent"], 70)
        self.assertAlmostEqual(data["goal_ratio"], 0.7)
        self.assertEqual(data["goal_remaining"], 6)
        self.assertFalse(data["goal_reached"])
        self.assertEqual(data["streak_days"], 3)
        self.assertEqual(data["total_reviewed"], 27)
        self.assertAlmostEqual(data["accuracy"], 0.75)
        self.assertEqual(data["due"], 2)
        self.assertEqual(len(data["heatmap"]), 84)
        self.assertTrue(data["heatmap"][-1]["is_today"])
        self.assertEqual(len(data["week"]), 7)
        self.assertEqual(data["week"][-1]["reviewed"], 14)

    def test_goal_percent_over_100(self):
        data = flashdrill.statistics_page_data(
            [], {}, {"2026-12-26": {"reviewed": 30}},
            goal=20, today=date(2026, 12, 26))
        self.assertEqual(data["goal_percent"], 150)
        self.assertEqual(data["goal_ratio"], 1.0)
        self.assertTrue(data["goal_reached"])


class DesktopWiringTests(unittest.TestCase):
    def test_dashboard_has_no_heatmap(self):
        src = read("flashdrill_app.py")
        dashboard = src.split("def _draw_dashboard")[1] \
            .split("def _toggle_favorite")[0]
        self.assertNotIn("heatmap_data", dashboard)
        self.assertIn("def _open_stats_page", src)
        self.assertIn("def _draw_stats_page", src)
        self.assertIn("statistics_page_data", src)
        self.assertIn("_open_stats_page", src)
        self.assertIn("stats_heatmap_legend", src)

    def test_strings_both_languages(self):
        for lang in ("zh", "en"):
            for key in ("stats_page", "stats_back", "stats_date",
                        "stats_weekday", "stats_goal_done",
                        "stats_streak", "stats_total_reviewed",
                        "stats_heatmap_legend", "stats_week"):
                self.assertIn(key, app.STRINGS[lang], f"{lang}:{key}")


class MobileWiringTests(unittest.TestCase):
    def test_no_native_select(self):
        index = read("mobile/index.html")
        self.assertNotIn("<select", index)
        self.assertNotIn("deck-select", index)
        for marker in ('id="deck-open"', 'id="deck-sheet"',
                       'id="deck-list"', 'id="stats-page"',
                       'id="stats-open"', 'id="stats-back"',
                       'id="stats-percent"', 'id="heatmap"',
                       'id="stats-week"'):
            self.assertIn(marker, index)
        # Heatmap lives only inside the statistics page now.
        self.assertGreater(index.index('id="heatmap"'),
                           index.index('id="stats-page"'))
        self.assertNotIn("goal-heat", index)

    def test_custom_deck_sheet_logic(self):
        js = read("mobile/app.js")
        for marker in ("openDeckSheet", "closeDeckSheet",
                       "deck-item", "deck-check", "renderStats",
                       "statsSummary", "openStats", "closeStats"):
            self.assertIn(marker, js)
        self.assertNotIn("deck-select", js)

    def test_no_clipped_control_text(self):
        css = read("mobile/style.css")
        self.assertIn("line-height:1.5", css)
        self.assertIn("min-height:52px", css)
        self.assertIn(".deck-open", css)
        self.assertIn("#stats-page", css)
        self.assertIn(".stats-ring", css)


if __name__ == "__main__":
    unittest.main()
