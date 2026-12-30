"""v3.10.110: iOS sheet/page rhythm (full-travel sheets,
page enter/exit, mode slide aligned with card advance)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SheetPageRhythmTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.110 iOS sheet/page rhythm"):]
        self.assertIn("--motion-open:460ms", tail)
        self.assertIn("--motion-close:280ms", tail)
        self.assertIn("--ease-sheet:cubic-bezier(.32,.72,0,1)", tail)
        self.assertIn("translate3d(0,100%,0)", tail)
        self.assertIn("page-rise", tail)
        self.assertIn("prefers-reduced-motion:reduce", tail)
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("return reduced ? 0 : 300;", js)
        self.assertIn("function closePage(id)", js)
        self.assertIn("function cancelPageExit(id)", js)
        self.assertIn('closePage("stats-page")', js)
        self.assertIn('closePage("match-page")', js)
        self.assertIn('closePage("blocks-page")', js)
        self.assertIn('closePage("sprint-page")', js)
        self.assertIn(
            '{ duration: 420, easing: "cubic-bezier(.22,1.15,.36,1)" }',
            js)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("motion-geometry", audit)
        self.assertIn("SHEET/PAGE RHYTHM LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
