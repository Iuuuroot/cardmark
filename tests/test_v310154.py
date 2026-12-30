"""v3.10.384: suspended counts agree everywhere.

Desktop deck_summaries/folder_summary counted suspended due
cards (dashboard excluded them) — an unclearable due badge.
Mobile mistakeSummary counted suspended mistakes while
scanMistakes/scopeCounts excluded them — the mistake button
gated into an empty queue. All three now exclude suspended.
"""
import pathlib, unittest
from datetime import date
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SuspendedCountsTests(unittest.TestCase):
    def test_desktop_summaries(self):
        cards, _ = f.parse_text("Q: q1\nA: a\n\nQ: q2\nA: b\n")
        for c in cards: c.source = "d.md"
        stats = {cards[0].id: {"suspended": True,
                               "due": "2020-01-01"},
                 cards[1].id: {"due": "2020-01-01"}}
        today = date(2026, 12, 30)
        self.assertEqual(
            f.deck_summaries(cards, stats, today)[0]["due"], 1)
        folder = {"id": "x", "name": "F", "decks": ["d.md"]}
        decks = [{"key": "d.md", "cards": cards}]
        self.assertEqual(
            f.folder_summary(folder, decks, stats, today)["due"],
            1)
    def test_mobile_mistake_summary(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function mistakeSummary")
        self.assertIn("cleanBool(rec.suspended)",
                      js[i:i + 700])
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
