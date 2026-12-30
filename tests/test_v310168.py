"""v3.10.384: sheet drag paint quantised.

paintSheetDrag wrote transform every pointermove/spring
frame including sub-pixel repeats over a blurred scrim.
Writes now quantise to half-pixel steps.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SheetPaintTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("state.lastPaintX", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
