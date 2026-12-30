"""v3.10.109: forced-colors (Windows High Contrast) state."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ForcedColorsTests(unittest.TestCase):
    def test_forced_block(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("forced-colors audit (390x844", css)
        tail = css[css.index("forced-colors audit (390x844"):]
        self.assertIn("@media (forced-colors:active)", tail)
        self.assertIn("border:1px solid ButtonText", tail)
        self.assertIn("background:Highlight", tail)
        self.assertIn("color:HighlightText", tail)
        self.assertIn(".heat-cell{forced-color-adjust:none", tail)
        self.assertIn(".mc-option.wrong{border:2px dashed", tail)
        self.assertIn("outline-color:Highlight", tail)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("forced-geometry", audit)
        self.assertIn("FORCED COLORS STATE LOST", audit)
        self.assertIn("[390,844,false,true]", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
