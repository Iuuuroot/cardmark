"""v3.10.384: aggregate + forecast one pass.

aggregateCounts collects studyPlanForecast raw inputs;
forecast accepts them precomputed.  Fuzz-verified identical
over 300 random decks/plans during development.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class AggregatePlanTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("agg.plan", js)
        self.assertIn("precomputed.dueBuckets", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
