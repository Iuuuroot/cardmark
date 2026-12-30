"""v3.10.109: MC dwell + iOS push transition."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class AdvanceTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("MC_FEEDBACK_OK_MS = 900", js)
        self.assertIn("MC_FEEDBACK_WRONG_MS = 1200", js)
        self.assertIn("CARD_ADVANCE_ENTER_MS = 420", js)
        self.assertIn("mcFeedbackPauseMs(\n          ok, prefersReducedMotion())", js)
        self.assertIn("transitionAdvance", js)
        self.assertIn("animateNextCardIn", js)
        self.assertIn("cubic-bezier(.22,1.15,.36,1)", js)
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.109 iOS rhythm"):]
        self.assertIn("--advance-in:420ms", tail)
        self.assertIn("feedback-rise", tail)
        self.assertIn("prefers-reduced-motion:reduce", tail)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("advance-geometry", audit)
        self.assertIn("ADVANCE RHYTHM LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
