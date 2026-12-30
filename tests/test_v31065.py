"""v3.10.74: screenshot-audit squeeze fixes — deck name
width, two-line list names, toast vs match header,
stale Blocks/Sprint copy, plan-switch floor width."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class SqueezeFixTests(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
    def test_deck_meta_hides_before_name_squeezes(self):
        self.assertIn(
            "@media (max-width:430px){.deck-meta{display:none}}",
            self.css)
    def test_list_names_wrap_two_lines(self):
        self.assertIn(
            ".deck-item-name,.palette-label{white-space:normal;",
            self.css)
        self.assertIn("-webkit-line-clamp:2", self.css)
        self.assertIn(".deck-item{padding-left:14px;gap:8px}",
                      self.css)
    def test_toast_bottom_on_full_pages(self):
        # match/stats share sheet-open scroll lock; the
        # sheet toast-to-top rule covered the match title.
        self.assertIn("body.stats-open #toast{top:auto;",
                      self.css)
    def test_plan_switch_floor_width(self):
        self.assertIn(".plan-switch{min-width:120px}",
                      self.css)
    def test_no_stale_deleted_mode_copy_in_lock(self):
        self.assertIn("先結束目前這一輪再玩配對\"", self.js)
        self.assertNotIn("再玩配對/方塊/競速", self.js)
        self.assertNotIn("before Match/Blocks/Sprint",
                         self.js)
    def test_audit_deck_geometry_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("deck-geometry", audit)
        self.assertIn("DECK NAME SQUEEZED", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
