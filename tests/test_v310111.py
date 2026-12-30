"""v3.10.111: iOS micro-rhythm (press/seg/toast/lists/
match/exam/reveal/grade-exit alignment)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MicroRhythmTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.111 iOS micro-rhythm"):]
        self.assertIn("--spring-press:cubic-bezier(.34,1.3,.42,1)", tail)
        self.assertIn("transform:scale(.965)", tail)
        self.assertIn("transform:scale(.98)", tail)
        self.assertIn("transform:scale(.92)", tail)
        self.assertIn(
            ".seg-indicator{transition:transform .38s", tail)
        self.assertIn("#toast.show{transition:transform .42s", tail)
        self.assertIn("list-rise", tail)
        self.assertIn("prefers-reduced-motion:reduce", tail)
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("gradeAdvanceBusy", js)
        self.assertIn("committed: true", js)
        self.assertIn('"#card .answer-label, #card .a"', js)
        self.assertIn('btn.style.animationDelay = (i * 35) + "ms";', js)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("micro-geometry", audit)
        self.assertIn("MICRO RHYTHM LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
