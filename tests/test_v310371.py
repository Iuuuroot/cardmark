"""v3.10.384 same-day lapse freeze, false statements."""
import unittest
from datetime import date
import flashdrill as f

class T(unittest.TestCase):
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
    def test_fsrs_alternation(self):
        rec = {"reps": 3, "interval": 15, "ease": 2.5,
               "fsrs_stability": 15, "fsrs_difficulty": 5,
               "last_reviewed": "2026-12-01"}
        for g in [1, 3, 1, 3, 1]:
            f.fsrs_update(rec, g, date(2026, 12, 30))
        self.assertEqual(rec["fsrs_stability"], 3.4653)
        self.assertEqual(rec["lapse_day"], "2026-12-30")
    def test_false_statement(self):
        self.assertEqual(f._false_statement("not Paris"), "Paris")
        self.assertEqual(f._false_statement("false"), "true")
        self.assertEqual(f._false_statement("否"), "是")
        self.assertEqual(f._false_statement("Paris"), "not Paris")

if __name__ == "__main__":
    unittest.main()
