"""v3.10.470: mistake book re-checked.

A hand-edited backup whose recent answers were written as
text ("0" instead of 0) dropped those answers entirely —
counters healed "3" and boolean settings healed "false",
but recent_results did not — so a just-missed card silently
left the mistake book and lifetime counters decided
instead.  Text spellings heal now on both sides.  A future
last_wrong stamp (clock skew, another timezone's backup)
also sorted ahead of every real miss on a score tie; it
caps at today now, like future daily records (v3.10.463).
"""
import pathlib
import unittest
from datetime import date

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
TODAY = date(2026, 12, 31)


class RecentTextSpellings(unittest.TestCase):
    def test_text_zero_keeps_card_in_book(self):
        rec = {"recent_results": ["0"], "right": 5,
               "wrong": 1, "reps": 3}
        self.assertGreater(flashdrill.mistake_score(rec), 0)

    def test_text_correct_demotes_and_graduates(self):
        self.assertAlmostEqual(
            flashdrill.mistake_score(
                {"recent_results": [0, "1"]}), 0.375)
        self.assertEqual(
            flashdrill.mistake_score(
                {"recent_results": ["false", "true", "true"]}),
            0.0)

    def test_spellings_and_junk(self):
        for value, want in (("0", 0), ("1", 1), ("off", 0),
                            ("on", 1), ("１", 1), ("+1", 1),
                            ("junk", None), ("", None),
                            (None, None), (float("nan"), None)):
            self.assertEqual(flashdrill._recent_entry(value),
                             want, repr(value))

    def test_clean_record_heals_text_entries(self):
        healed = flashdrill._clean_record(
            {"recent_results": ["0", "off", "junk", 1, None]})
        self.assertEqual(healed["recent_results"], [0, 0, 1])

    def test_mobile_mirror(self):
        self.assertIn("function recentEntry(item)", JS)
        self.assertIn("value.map(recentEntry)", JS)
        self.assertIn("recentEntries(out.recent_results)", JS)


class FutureLastWrong(unittest.TestCase):
    def _cards(self):
        cards = [flashdrill.Card(q, "a")
                 for q in ("old", "future", "today", "junk")]
        stats = {
            cards[0].id: {"recent_results": [0],
                          "last_wrong": "2026-12-30"},
            cards[1].id: {"recent_results": [0],
                          "last_wrong": "2999-01-01"},
            cards[2].id: {"recent_results": [0],
                          "last_wrong": "2026-12-31"},
            cards[3].id: {"recent_results": [0],
                          "last_wrong": "junk"},
        }
        return cards, stats

    def test_future_stamp_caps_at_today(self):
        cards, stats = self._cards()
        got = [c.question for c in flashdrill.mistake_cards(
            cards, stats, today=TODAY)]
        # Future == today (deck order breaks the tie), then
        # yesterday, junk last — never future first by years.
        self.assertEqual(got, ["future", "today", "old", "junk"])
        self.assertEqual(
            flashdrill._neg_date_key("2999-01-01", TODAY),
            flashdrill._neg_date_key("2026-12-31", TODAY))

    def test_mobile_mirror(self):
        self.assertIn("function lastWrongKey(rec, todayKey)", JS)
        self.assertIn("lastWrongKey(rec, todayKey)", JS)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
