"""v3.10.95: stats-hero text column reclaimed at 320px."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StatsHeroTests(unittest.TestCase):
    def test_very_narrow_hero(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("stats-hero very-narrow squeeze audit", css)
        self.assertIn(".stats-hero{padding:16px;gap:8px}", css)
        self.assertIn(".stats-ring-wrap{width:80px;height:80px}", css)
        self.assertIn("#stats-percent{font-size:20px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("stats-hero-geometry", audit)
        self.assertIn("STATS HERO COLUMN SQUEEZED", audit)
        self.assertIn("v.dateW<130", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
