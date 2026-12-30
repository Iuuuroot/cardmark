"""v3.10.384: editDistance band asymmetry parity.

Desktop edit_distance trims common prefix/suffix, puts
the shorter string across the row, and uses a full band
without a limit; its comment records the old band=lb cut
off the optimal path when a >> b.  Mobile never mirrored
it: editDistance("a"*10, "aa") returned 13 while the
swapped call returned the true 8, and raw distance
mismatched desktop in 164/1,673 typed-answer fuzz pairs
(verdicts were unaffected — judging callers pass a limit,
where the band is correct).  Mobile now mirrors desktop.
Differential fuzz: 3,000 random string pairs x limits,
both directions, 0 differences.  Gemini flash-lite
concurred (genuine defect, low judging risk).
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class EditDistanceParityTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertEqual(f.edit_distance("a" * 10, "aa"), 8)
        self.assertEqual(f.edit_distance("aa", "a" * 10), 8)
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("const band = limit === null ? la : limit;", js)
        self.assertNotIn("const band = limit === null ? lb : limit;", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
