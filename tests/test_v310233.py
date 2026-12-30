"""v3.10.384: stats metric scope/denominator subtitles."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StatsSubtitleTests(unittest.TestCase):
    def test_subtitles_present(self):
        html = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
        for el in ("s-streak-detail", "s-total-detail", "s-due-detail"):
            self.assertIn(f'id="{el}"', html)
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        for key in ("statsStreakDetail", "statsTotalDetail",
                    "statsDueDetail"):
            self.assertEqual(js.count(key + ":"), 2, key)  # zh + en
        self.assertIn('{ total: data.totalCards }', js)
        self.assertIn('{ today: data.todayReviewed }', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
