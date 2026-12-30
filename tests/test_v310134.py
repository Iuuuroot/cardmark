"""v3.10.384: FSRS optimizer log-entry parity.

Desktop fsrs_optimize unpacks exactly 3 fields and
truncates grade with int().  Mobile accepted entries of
any length >= 3 and kept fractional grades: 60 samples
of [10, 1.5, 20] adopted scale 0.5 on desktop (grade
truncates to 1, lapse) but scale 2.0 on the phone (1.5
counts as recall) — opposite scheduling from the same
log.  Mobile now requires exactly 3 fields and truncates
grade.  Gemini flash-lite concurred.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FsrsOptimizeEntryTests(unittest.TestCase):
    def test_desktop_reference(self):
        recs = [{"fsrs_log": [[10, 1.5, 20.0]] * 60}]
        self.assertEqual(f.fsrs_optimize(recs)["scale"], 0.5)
        recs = [{"fsrs_log": [[10, 3, 20.0, 99]] * 60}]
        self.assertEqual(f.fsrs_optimize(recs)["samples"], 0)
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("e.length !== 3", js)
        self.assertIn("Math.trunc(rawGrade)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
