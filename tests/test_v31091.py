"""v3.10.91: home deck-row name keeps its floor at 320px."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckRowTests(unittest.TestCase):
    def test_narrow_reclaim(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("v3.10.91: home deck-row squeeze audit", css)
        self.assertIn(".deck-row{gap:8px}", css)
        self.assertIn(".deck-open{padding-inline:12px;gap:6px}", css)
        self.assertIn(".deck-cover{margin-right:0}", css)
        self.assertIn(".star{width:44px;height:44px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("deck-row-geometry", audit)
        self.assertIn("DECK ROW SQUEEZED", audit)
    def test_historical_comment_labels(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        for label in ("v3.10.86: sheet header", "v3.10.87: stats heatmap",
                      "v3.10.88: filter chip", "v3.10.89: toast width"):
            self.assertIn(label, css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
