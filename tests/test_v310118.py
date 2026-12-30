"""v3.10.384: suspended cards leak into scopes and counts.

Suspend promises "it will not appear" and mobile filterCards
has excluded suspended from every mode since v3.10.58, but
measured on v3.10.117: desktop due/mistakes/leeches practice
scopes still served suspended cards, and due counts
(dashboard, scope chips, deck header, stats page), the
14-day forecast, study-plan unseen/due quotas and the
today-recommendation pools counted them on both ends — home
said "5 due" while the queue held 2, a badge that could
never clear.  Suspended now excludes from every practice
scope and active count; lifetime totals (total cards,
right/wrong) and search/browser still see the card.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 30)
CARDS = [f.Card(question=f"q{i}", answer="a") for i in range(3)]
STATS = {CARDS[0].id: {"due": "2026-12-30", "suspended": True,
                       "wrong": 5, "right": 0}}
class SuspendedTests(unittest.TestCase):
    def test_scopes_exclude(self):
        for scope, want in (("all", 2), ("due", 2),
                            ("mistakes", 0), ("leeches", 0),
                            ("missed", 0)):
            got = f.practice_scope_cards(CARDS, STATS, scope,
                                         TODAY)
            self.assertEqual(len(got), want, scope)
    def test_counts_exclude(self):
        dash = f.dashboard_stats(CARDS, STATS, today=TODAY)
        self.assertEqual(dash["due"], 2)
        self.assertEqual(dash["total"], 3)   # lifetime kept
        self.assertEqual(dash["wrong"], 5)   # history kept
        self.assertEqual(
            f.due_forecast(CARDS, STATS, today=TODAY)[0]["due"], 0)
        plan = f.study_plan_forecast(CARDS, STATS, today=TODAY)
        self.assertEqual((plan["total"], plan["unseen"],
                          plan["due_today"]), (2, 2, 0))
        rec = f.today_recommendation(CARDS, STATS, today=TODAY)
        self.assertEqual((rec["available_mistakes"],
                          rec["available_new"]), (0, 2))
    def test_search_still_finds(self):
        self.assertEqual(len(f.search_cards(CARDS, "q0")), 1)
    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        # v3.10.384: suspended checks go through cleanBool
        # so suspended:"false" does not vanish the card.
        self.assertIn(
            "if (rec && cleanBool(rec.suspended)) continue;", js)
        # v3.10.384: statsSummary early-continues on suspended
        self.assertIn("if (cleanBool(rec.suspended)) continue;", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
