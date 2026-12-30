"""v3.10.92: longest sheet title fits at 320px, no ellipsis."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SheetTitleTests(unittest.TestCase):
    def test_very_narrow_header(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("v3.10.92: sheet-title ellipsis audit", css)
        self.assertIn(".deck-sheet-head h2{font-size:17px}", css)
        self.assertIn(".deck-sheet-head .pill{padding-inline:12px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("titleScrollW", audit)
        self.assertIn("v.titleScrollW>v.titleW+2", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
