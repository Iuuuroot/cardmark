"""v3.10.384: SM-2/FSRS interval rounding parity.

Differential fuzz (desktop vs mobile, 2,000 random records)
found 47 mismatches, all interval off by one at exact .5
products: Python round() is banker's rounding (1 x 2.5 -> 2,
365 x 1.3 -> 474) while JS Math.round is half-up (-> 3,
475), so the same synced deck graded on phone vs desktop
landed different due dates.  Desktop interval rounding is
now half-up; the fuzz re-runs at 0/2000.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 30)
class HalfUpTests(unittest.TestCase):
    def test_sm2_half_products(self):
        rec = {"reps": 2, "interval": 1, "ease": 2.5}
        self.assertEqual(
            f.sm2_update(dict(rec), 3, TODAY)["interval"], 3)
        rec = {"reps": 5, "interval": 365, "ease": 1.3}
        self.assertEqual(
            f.sm2_update(dict(rec), 3, TODAY)["interval"], 475)
    def test_round_half_up(self):
        self.assertEqual([f._round_half_up(x) for x in
                          (2.5, 3.5, 474.5, 2.4, 2.6)],
                         [3, 4, 475, 2, 3])
    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("Math.round(", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
