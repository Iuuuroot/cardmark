"""v3.10.109: short-landscape match/stats use four columns."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class LandscapeMatchTests(unittest.TestCase):
    def test_landscape_rules(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("landscape match/stats audit", css)
        self.assertIn(".match-grid{grid-template-columns:repeat(4,minmax(0,1fr))}", css)
        self.assertIn(".stats-metrics{grid-template-columns:repeat(4,minmax(0,1fr))}", css)
        self.assertIn("#match-page,#stats-page{max-width:860px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("matchCols", audit)
        self.assertIn("statsCols", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
