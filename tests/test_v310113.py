"""v3.10.384: iOS theme/stats rhythm (theme crossfade,
stats/badge entrance, drop fade, shake unified)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ThemeStatsRhythmTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        tail = css[css.index("v3.10.384 theme"):]
        self.assertIn("html.theme-switching", tail)
        self.assertIn("background-color .22s", tail)
        self.assertIn(".badge-cell:nth-child(n+9)", tail)
        self.assertIn("@keyframes badge-grow", tail)
        self.assertIn("@keyframes drop-fade", tail)
        self.assertIn("#typed-input.shake,#blocks-input.shake", tail)
        self.assertIn("prefers-reduced-motion:reduce", tail)
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("themeSwitchTimer", js)
        self.assertIn('classList.add("theme-switching")', js)
        self.assertIn("Math.min(heatIndex++, 60) * 4", js)
        self.assertIn("weekIndex++ * 30", js)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("theme-geometry", audit)
        self.assertIn("THEME/STATS RHYTHM LOST", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
