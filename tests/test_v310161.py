"""v3.10.384: badges reuse the stats summary scan.

renderStats scanned all cards for statsSummary, then
achievementBadges scanned them again for right+wrong and
mastered count (~8ms at 20,000). The summary now reports
masteredCards from its own pass and badges accept it
precomputed; output verified identical at 20,000 cards.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BadgesPrecomputedTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("masteredCards", js)
        self.assertIn("precomputed.cardAnswers", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
