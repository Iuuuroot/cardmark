"""v3.10.83: sheet action pills wrap instead of crushing."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SheetActionsTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".sheet-actions .pill{flex:1 1 110px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("cover-actions-geometry", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
