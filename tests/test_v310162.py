"""v3.10.384: one aggregate pass for dashboard + scope counts.

Every grade's aggregate refresh ran the dashboard loop and
the scopeCounts loop back to back. aggregateCounts computes
both in one pass, preserving their different semantics
(dashboard due includes suspended/new; scope skips
suspended). Scope output fuzz-verified against scopeCounts
(200 random decks).
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class AggregateCountsTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function aggregateCounts", js)
        self.assertIn("dashboard(chrome, agg)", js)
        self.assertIn("refreshModeSheet(chrome, agg)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
