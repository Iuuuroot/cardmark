"""v3.10.74: card-action icon row shares width evenly
(five fixed 56px buttons = 328px cut the hint button
off at 320px); today title / plan subtitle clamp to
three lines (screenshot audit, Gemini-confirmed)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class SqueezeTests(unittest.TestCase):
    def test_icon_row_flexes(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(
            ".hint-next.icon-row .icon-btn{flex:1 1 0;"
            "min-width:0;", css)
        self.assertIn(
            "max-width:var(--control-h-lg)}", css)
        # five buttons at the 56px cap + 4x12px gaps
        self.assertEqual(5 * 56 + 4 * 12, 328)

    def test_three_line_clamps(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(
            ".today-main strong{-webkit-line-clamp:3;",
            css)
        self.assertIn(
            ".plan-main small{-webkit-line-clamp:3;",
            css)

    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("icon-row-geometry", audit)
        self.assertIn("ICON ROW OFFSCREEN", audit)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
