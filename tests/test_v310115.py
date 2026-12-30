"""v3.10.165: iOS scroll/edge + partner checklist fixes
(Learn self-grade fallback, Learn/MC end buttons, MC never
silently degrades, no false save success)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ScrollEdgeTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.165 scroll"):]
        self.assertIn("position:sticky;top:19px", tail)
        self.assertIn("head-scrolled", tail)
        self.assertIn(".edge-dragging", tail)
        self.assertIn("touch-action:pan-y", tail)
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function edgeBackRelease", js)
        self.assertIn("installEdgeBack();", js)
        self.assertIn("pageExitSuppress", js)
        self.assertIn("head-scrolled", js)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("scroll-geometry", audit)
        self.assertIn("SCROLL/EDGE LOST", audit)
    def test_checklist(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        html = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
        self.assertIn("selfGrade: true", js)
        self.assertIn("function mcBuildableCards", js)
        self.assertIn("function exitLearn", js)
        self.assertIn("function exitMc", js)
        self.assertIn('id="learn-exit"', html)
        self.assertIn('id="mc-exit"', html)
        self.assertIn("if (flushOrWarn()) toast(t(\"suspendDone\"))", js)
        self.assertIn("if (flushOrWarn()) toast(t(\"restoreDone\"", js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.165")
if __name__ == "__main__":
    unittest.main()
