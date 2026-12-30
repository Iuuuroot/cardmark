"""v3.10.384 huge-number false statement; zero plan quota."""
import unittest
from datetime import date
import flashdrill as f
class T(unittest.TestCase):
    def test_huge_number(self):
        out = f._false_statement("9" * 5000)
        self.assertEqual(out, "1" + "0" * 5000)
        self.assertEqual(f._false_statement("year 1945"),
                         "year 1946")
        self.assertEqual(f._false_statement("1.5"), "2.5")
    def test_zero_budget_assigns_nothing(self):
        cards = [f.Card(f"q{i}", f"a{i}") for i in range(10)]
        info = f.study_plan_forecast(
            cards, {}, {},
            {"target_date": "2027-01-08", "daily_new": 0,
             "daily_review": 0}, today=date(2026, 12, 30))
        self.assertEqual(info["required_new"], 1)
        self.assertEqual(info["new_quota"], 0)
        self.assertEqual(info["today_target"], 0)
        self.assertTrue(all(d["new"] == 0
                            for d in info["forecast"]))
        self.assertEqual(info["status"], "behind")
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
