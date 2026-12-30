"""v3.10.74: 14-day due forecast on the Statistics page."""
import datetime
import unittest

import flashdrill as f

TODAY = datetime.date(2026, 12, 29)


def card(q):
    cards, _ = f.parse_text(f"Q: {q}\nA: a\n")
    return cards[0]


class DueForecastTests(unittest.TestCase):
    def test_overdue_folds_into_today(self):
        cards = [card("a"), card("b"), card("c"), card("d")]
        stats = {
            cards[0].id: {"due": "2026-12-20"},   # overdue
            cards[1].id: {"due": "2026-12-29"},   # today
            cards[2].id: {"due": "2027-01-05"},   # +7
            cards[3].id: {"due": "2027-03-01"},   # beyond window
        }
        fc = f.due_forecast(cards, stats, 14, TODAY)
        self.assertEqual(len(fc), 14)
        self.assertEqual(fc[0]["due"], 2)
        self.assertTrue(fc[0]["is_today"])
        self.assertEqual(fc[7]["due"], 1)
        self.assertEqual(sum(d["due"] for d in fc), 3)

    def test_new_junk_and_duplicates_excluded(self):
        cards = [card("a"), card("a"), card("b")]
        stats = {cards[0].id: {"due": "junk"},
                 cards[2].id: {}}
        fc = f.due_forecast(cards, stats, 14, TODAY)
        self.assertEqual(sum(d["due"] for d in fc), 0)

    def test_days_clamped(self):
        self.assertEqual(len(f.due_forecast([], {}, 0, TODAY)), 14)
        self.assertEqual(len(f.due_forecast([], {}, 999, TODAY)), 60)

    def test_statistics_page_includes_forecast(self):
        data = f.statistics_page_data([], {}, {}, 20, TODAY)
        self.assertEqual(len(data["forecast"]), 14)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
