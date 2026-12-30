"""v3.10.80: stats-hero ring steps down on narrow,
shorter English placeholders and share title."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class StatsHeroTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        for frag in (
            ".stats-hero{padding:20px;gap:12px}",
            ".stats-ring-wrap{width:92px;height:92px}",
            "#stats-percent{font-size:24px}"):
            self.assertIn(frag, css)

    def test_short_copy(self):
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        self.assertIn(
            'palettePh: "Search decks, modes or features…"', js)
        self.assertIn(
            'search: "Search cards / #tag"', js)
        self.assertIn('shareTitle: "Share pack"', js)
        self.assertNotIn(
            'shareTitle: "Share pack (.cardmark.json)"', js)

    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("stats-hero-geometry", audit)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
