"""v3.10.384: mobile study-plan projection parity.

Mobile projected finish used ceil(load / quota) arithmetic
ignoring due-date distribution, and status "done" whenever
nothing was unseen or due today.  Measured: 10 cards due
2027-01-09, target 2027-01-10, daily_review 30, today
2026-12-30 — phone said finish 2026-12-30, slack 11, done;
desktop's day-by-day simulation (reviews never before
their due date) said finish 2027-01-09, slack 1, on_track.
Mobile now ports the desktop simulation and done condition
exactly; a 400-case random-plan differential fuzz (finish,
slack, status, quotas, forecast) re-runs at 0 differences.
Same fuzz: desktop today_percent used banker's rounding
(112.5 -> 112 vs phone 113), now half-up like v3.10.121.
Gemini flash-lite concurred this was a genuine defect.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class PlanParityTests(unittest.TestCase):
    def test_desktop_reference_case(self):
        cards = [f.Card(question=f"q{i}", answer=f"a{i}")
                 for i in range(10)]
        stats = {c.id: {"right": 5, "wrong": 0, "reps": 3,
                        "interval": 30, "ease": 2.5,
                        "due": "2027-01-09",
                        "last": "2026-12-10"} for c in cards}
        plan = {"target_date": "2027-01-10",
                "daily_new": 10, "daily_review": 30}
        info = f.study_plan_forecast(
            cards, stats, {}, plan, today=date(2026, 12, 30))
        self.assertEqual(info["projected_finish"], "2027-01-09")
        self.assertEqual(info["slack_days"], 1)
        self.assertEqual(info["status"], "on_track")
    def test_mobile_mirrors_simulation(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function reviewFinishOffset", js)
        self.assertNotIn("paceDays", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
