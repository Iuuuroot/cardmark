"""v3.10.384: match-unavailable toast states count and limit."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MatchNoTests(unittest.TestCase):
    def test_toast_explains(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('toast(t("matchNo", { n: pairsFound }));', js)
        self.assertIn("80 字內", js)
        self.assertIn("80 characters", js)
        self.assertIn("MATCH_MAX_TEXT = 80", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
