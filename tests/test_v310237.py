"""v3.10.384: sheet drag keeps keyboard lift."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SheetKbTests(unittest.TestCase):
    def test_drag_paint_subtracts_kb(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('"px - var(--kb,0px)),0)"', js)
        self.assertIn("function kbPx()", js)
        self.assertIn("state.height + 48 + kbPx()", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
