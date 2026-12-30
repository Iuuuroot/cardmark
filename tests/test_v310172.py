"""v3.10.384: stacked sheets blur once.

Lower open sheets get .sheet-under and drop backdrop-filter;
top sheet (focus-stack top) keeps the single blur layer.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SheetUnderTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("sheet-under", js)
        self.assertIn(".sheet-under", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
