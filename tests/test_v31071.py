"""v3.10.74: plan reminder switch label no longer
slides under the switch track (centered nowrap pill
text overflowed symmetrically over it at 320px);
deck-list narrow rows slim cover/check/gaps, names
clamp to three lines; palette hint may wrap; folder
names clamp to three lines."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class SqueezeTests(unittest.TestCase):
    def css(self):
        return (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")

    def test_plan_switch_label(self):
        css = self.css()
        self.assertIn(
            ".plan-switch{justify-content:flex-start;"
            "text-align:left;", css)
        self.assertIn("white-space:normal;"
                      "overflow-wrap:anywhere;", css)
        self.assertIn("align-self:stretch;padding-left:58px}",
                      css)

    def test_deck_row_narrow(self):
        css = self.css()
        self.assertIn(".deck-item{gap:6px;padding:10px}",
                      css)
        self.assertIn(
            ".deck-item-cover{width:42px;height:42px}",
            css)
        self.assertIn(".deck-check{width:18px}", css)
        self.assertIn(".deck-item-name{-webkit-line-clamp:3}",
                      css)

    def test_palette_hint_wraps(self):
        css = self.css()
        self.assertIn(".palette-hint{max-width:38%;"
                      "text-align:right;", css)
        self.assertIn(
            ".folder-item .deck-item-name"
            "{-webkit-line-clamp:3}", css)

    def test_audit_guard(self):
        harness = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("plan-switch-geometry", harness)
        self.assertIn("PLAN SWITCH LABEL OVERLAP", harness)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
