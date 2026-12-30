"""v3.10.87: heatmap fits narrow panel, badges count one line."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class HeatmapTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".stats-panel .heatmap{grid-template-rows:repeat(7,14px);", css)
        self.assertIn(".badges-count{white-space:nowrap;flex:0 0 auto}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("heatmap-geometry", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
