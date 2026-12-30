"""v3.10.74: NumberFlow non-digit runs grouped — English
metric units ("0 days") no longer spaced per letter by
the flex gap in dashboard/stats strong tiles."""
import pathlib, re, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class UnitSpacingTests(unittest.TestCase):
    def test_nondigit_runs_grouped(self):
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        self.assertIn(
            r"value.match(/[0-9]|[^0-9]+/g)", js)
        # grouping semantics mirror the JS regex
        self.assertEqual(
            re.findall(r"[0-9]|[^0-9]+", "0 days"),
            ["0", " days"])
        self.assertEqual(
            re.findall(r"[0-9]|[^0-9]+", "12%"),
            ["1", "2", "%"])
        self.assertEqual(
            re.findall(r"[0-9]|[^0-9]+", "0 天"),
            ["0", " 天"])
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
