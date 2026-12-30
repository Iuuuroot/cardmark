"""v3.10.384: match-unavailable toast does not crash."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MatchCrashTests(unittest.TestCase):
    def test_pairs_saved_before_null(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("const pairsFound = match.pairs;", js)
        self.assertIn('toast(t("matchNo", { n: pairsFound }));', js)
        self.assertNotIn('toast(t("matchNo", { n: match.pairs }));', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
