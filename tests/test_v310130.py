"""v3.10.384: count-cap healing parity.

Desktop count healing clamps every count (right/wrong/
reps/interval, daily reviewed/correct) to
MAX_SAFE_COUNT = 1,000,000,000.  Mobile safeNum floored
at 0 with no upper cap: stored right=1e20 healed to 1e9
on desktop but stayed 1e20 on the phone, dominating
badge totals, accuracy, mastery and merge-strength
comparisons, and round-tripping through backup (desktop
caps it, mobile re-inflates from its own copy).  All
other shapes (negative, fractional, string, bool, null,
array, object) already matched.  safeNum now caps at
1e9; every call site is count-like.  Gemini flash-lite
concurred.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class CountCapTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertEqual(f.MAX_SAFE_COUNT, 1_000_000_000)
        self.assertEqual(
            f._clean_record({"right": 1e20})["right"],
            1_000_000_000)
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("Math.min(1000000000,", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
