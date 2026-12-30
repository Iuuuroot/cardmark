"""v3.10.74: segmented capsule exact placement."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SegCapsuleTests(unittest.TestCase):
    def test_exact_offset_placement(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("on.offsetLeft", js)
        self.assertIn("on.offsetTop", js)
        self.assertIn("on.offsetWidth", js)
        self.assertIn("on.offsetHeight", js)
        self.assertIn("on.offsetHeight / 48", js)
    def test_scope_labels_not_reset_by_render(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('el.classList.contains("scope")', js)
    def test_fallback_and_remeasure_triggers(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("seg-fallback", js)
        self.assertIn(".modes.seg-fallback .mode.scope.on", css)
        self.assertIn("document.fonts.ready", js)
        self.assertIn("orientationchange", js)
        self.assertIn("seg-noanim", css)
    def test_audit_guard(self):
        js = (ROOT/"tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("SEG INDICATOR MISALIGNED", js)
        self.assertIn("seg-geometry", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
