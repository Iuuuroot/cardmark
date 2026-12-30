"""v3.10.109: short-landscape sheets widen, mode tiles one row."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class LandscapeSheetTests(unittest.TestCase):
    def test_landscape_rules(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("landscape sheet audit", css)
        self.assertIn(".sheet-card{width:min(760px,100%)}", css)
        self.assertIn(".mode-grid{grid-template-columns:repeat(4,minmax(0,1fr))}", css)
        self.assertIn("grid-template-columns:1fr 1fr;gap:0 var(--space-3)", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("sheetW", audit)
        self.assertIn("modeCols", audit)
        self.assertIn("moreCols", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
