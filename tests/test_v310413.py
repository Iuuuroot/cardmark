"""v3.10.413: statistics charts in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class StatsChartState(unittest.TestCase):
    def test_all_zero_charts_are_empty(self):
        state = flashdrill.stats_chart_state
        self.assertEqual(
            state([], []),
            {"week_total": 0, "forecast_total": 0,
             "week_empty": True, "forecast_empty": True})
        self.assertTrue(state(None, None)["week_empty"])
        # Junk rows count as zero, negatives never subtract.
        self.assertEqual(
            state([{"reviewed": 0}, {"reviewed": 3}, None,
                   {"reviewed": "junk"}],
                  [{"due": 2}, {"due": -5}]),
            {"week_total": 3, "forecast_total": 2,
             "week_empty": False, "forecast_empty": False})

    def test_mobile_hints_empty_notes_and_today_label(self):
        self.assertIn("function statsChartState", JS)
        self.assertIn("statsChartState(data.week, data.forecast)", JS)
        for key in ("statsWeekHint", "statsWeekEmpty",
                    "statsForecastHint", "statsForecastEmpty"):
            self.assertIn(key, JS)
            self.assertIn(key, HTML)
        self.assertIn("近 7 天還沒有複習紀錄", JS)
        self.assertIn("未來 14 天沒有排定的複習", JS)
        self.assertIn("No reviews in the last 7 days yet", JS)
        self.assertIn("Nothing scheduled in the next 14 days", JS)
        # Today is a word, not only colour + hover tooltip.
        self.assertIn('day.isToday\n          ? t("statsToday")', JS)
        self.assertIn("近 12 週每天複習多少", JS)
        self.assertIn("近 7 天每天複習幾張", JS)

    def test_desktop_hints_empty_notes_and_today_label(self):
        self.assertIn("flashdrill.stats_chart_state(", APP)
        for key in ("stats_week_hint", "stats_week_empty",
                    "stats_forecast_hint", "stats_forecast_empty"):
            self.assertIn(key, APP)
        self.assertIn("近 7 天還沒有複習紀錄", APP)
        self.assertIn("未來 14 天沒有排定的複習", APP)
        self.assertIn('self._t("stats_today") if day["is_today"]',
                      APP)
        self.assertIn("近 12 週每天複習多少", APP)
        self.assertIn("Reviews per day, last 7 days", APP)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{flashdrill.__version__}"',
                      (ROOT / "flashdrill.py").read_text())
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f"cardmark-v{flashdrill.__version__}",
                      (ROOT / "mobile/sw.js").read_text())


if __name__ == "__main__":
    unittest.main()
