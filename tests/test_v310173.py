"""v3.10.384: mode entry filters scope once.

Learn/Match/Typed/Test/Blocks/Sprint filtered twice, MC
three times, per entry tap.  One local per entry now.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ModeEntryTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("const mcPool = practiceCards();", js)
        self.assertIn("const learnCards = practiceCards();", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
