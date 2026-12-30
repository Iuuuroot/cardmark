"""v3.10.112: iOS keyboard/search rhythm (sheet lift above
keyboard, filter renders still, empty states rise)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class KeyboardSearchRhythmTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.112 keyboard"):]
        self.assertIn("--kb:0px", tail)
        self.assertIn("calc(-1*var(--kb,0px))", tail)
        self.assertIn("body.kb-open", tail)
        self.assertIn("transition-duration:320ms", tail)
        self.assertIn("#browser-list.no-enter .browser-item", tail)
        self.assertIn(".palette-empty", tail)
        self.assertIn("prefers-reduced-motion:reduce", tail)
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setProperty(\n      "--kb"', js)
        self.assertIn("raw > 80", js)
        self.assertIn('classList.add("kb-open")', js)
        self.assertIn("list.dataset.entered", js)
        self.assertIn('box.querySelector(".result")', js)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("kb-geometry", audit)
        self.assertIn("KB/SEARCH RHYTHM LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
