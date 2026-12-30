"""v3.10.74: sheet clipping structural hardening."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class SheetClippingTests(unittest.TestCase):
    def test_structural_no_compress(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".sheet-card>*{flex:0 0 auto}", css)
        self.assertIn("#mode-sheet .sheet-card>*{min-height:min-content}", css)
        self.assertIn("min-height:fit-content", css)
        self.assertIn(".modes .mode{flex:0 0 auto}", css)
        # scope row overflow visible (never sliced)
        self.assertIn("#mode-sheet .modes{overflow:visible}", css)
    def test_toast_top_when_sheet_open(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("body.sheet-open #toast{bottom:auto;", css)
    def test_ui_audit_short_viewport_and_modes_guard(self):
        js = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("[360,640,true]", js)
        self.assertIn("MODES ROW COMPRESSED", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
