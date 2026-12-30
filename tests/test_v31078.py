"""v3.10.80: modes-open label one line, status
ellipsizes, narrow row padding."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class ModesOpenTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        for frag in (
            "#modes-open-label{white-space:nowrap;"
            "flex:0 0 auto}",
            ".modes-open-current{min-width:0;"
            "overflow:hidden;",
            ".modes-open,.deck-open{padding-inline:16px;"
            "gap:8px}"):
            self.assertIn(frag, css)

    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("modes-open-geometry", audit)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
