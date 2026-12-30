"""v3.10.384: stats hero writes guarded."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StatsHeroTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setText($("stats-date")', js)
        self.assertIn('setAttr(ringWrap, "aria-valuenow"', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
