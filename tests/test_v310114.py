"""v3.10.384: iOS gesture follow (slop-subtracted swipe/sheet
drag, smooth rubber band, hold-then-flick, anchored release
velocity, long-press chrome)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class GestureFollowTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.384 gesture"):]
        self.assertIn("-webkit-touch-callout:none", tail)
        self.assertIn("touch-action:manipulation", tail)
        self.assertIn("user-select:text", tail)
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("SWIPE_DEAD_ZONE_PX", js)
        self.assertIn("function gestureVelocity", js)
        self.assertIn("state.grabOffset", js)
        self.assertIn("(measured || duration <= 350)", js)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("gesture-geometry", audit)
        self.assertIn("GESTURE FOLLOW LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
