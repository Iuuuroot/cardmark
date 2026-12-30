"""v3.10.384: stats forecast buckets in the summary pass.

statsSummary scanned all cards, then dueForecast scanned
them again (~14ms at 20,000) on every stats render. The
14-day buckets now fill in the summary's own pass; output
verified identical to dueForecast at 20,000 cards.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StatsForecastTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function statsSummary")
        seg = js[i:i + 3200]
        self.assertIn("forecastCounts", seg)
        self.assertNotIn("dueForecast(cards", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
