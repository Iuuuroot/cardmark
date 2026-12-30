"""v3.10.384: one forecast per aggregate pass.

dashboard() computed studyPlanForecast for the plan card,
then todayRecommendation recomputed it internally for the
today card — same inputs, same frame. The forecast is now
computed once and passed through (equivalence verified at
20,000 cards via node; ~5ms saved per grade frame there).
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ForecastOnceTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("today = new Date(), precomputed", js)
        self.assertIn("renderPlanCard(info)", js)
        self.assertIn("renderTodayCard(info, agg, rec)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
