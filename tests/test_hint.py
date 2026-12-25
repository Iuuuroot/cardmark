"""v3.1.0 additions: Hint: parsing, auto hints, skip （下一題）.

The hint button must never reveal the answer: deck hints are shown
verbatim, auto hints only carry first character + length + tags,
and very short answers are never spelled out.  Skipping advances
without touching stats, daily counts or session counters.
"""

import unittest
from pathlib import Path

import flashdrill
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


class TestHintParsing(unittest.TestCase):
    def test_hint_before_answer_multiline(self):
        cards, issues = flashdrill.parse_text(
            "Q: What does HTTP 404 mean? #web\n"
            "Hint: The server looked,\nbut the page is not there.\n"
            "A: Resource not found\nTags: http\n")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].hint,
                         "The server looked,\nbut the page is not there.")
        self.assertEqual(cards[0].answer, "Resource not found")

    def test_hint_after_answer(self):
        cards, _ = flashdrill.parse_text(
            "Q: 水的化學式？\nA: H2O\nHint: 兩個氫一個氧\n\n"
            "Q: Next?\nA: yes\n")
        self.assertEqual(cards[0].hint, "兩個氫一個氧")
        self.assertEqual(cards[1].hint, "")

    def test_no_hint_defaults_empty(self):
        cards, _ = flashdrill.parse_text("Q: a?\nA: b\n")
        self.assertEqual(cards[0].hint, "")

    def test_format_text_card_round_trips_hint(self):
        block = flashdrill.format_text_card(
            "Q text", "A text", ["tag"], hint="a nudge")
        cards, issues = flashdrill.parse_text(block)
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].hint, "a nudge")


class TestAutoHint(unittest.TestCase):
    def test_deck_hint_wins(self):
        card = flashdrill.Card("q", "secret answer", hint="my hint")
        self.assertEqual(flashdrill.hint_for(card), "my hint")

    def test_auto_hint_never_contains_full_answer(self):
        for answer in ("Resource not found on the server.", "H2O",
                       "玉山", "git init", "def"):
            card = flashdrill.Card("q", answer, tags=["web"])
            for language in ("zh", "en"):
                hint = flashdrill.hint_for(card, language)
                self.assertNotIn(answer, hint, (answer, language))
                self.assertTrue(hint)

    def test_auto_hint_has_first_char_length_tags(self):
        card = flashdrill.Card("q", "Resource not found", tags=["web"])
        hint = flashdrill.hint_for(card, "zh")
        self.assertIn("R", hint)
        self.assertIn("#web", hint)
        self.assertIn("16", hint)  # compact length

    def test_short_answer_first_char_hidden(self):
        card = flashdrill.Card("台灣最高的山？", "玉山")
        self.assertNotIn("玉", flashdrill.hint_for(card))

    def test_reverse_hint_describes_question(self):
        card = flashdrill.Card("What does HTTP 404 mean?",
                               "Not found", hint="deck hint")
        hint = flashdrill.hint_for(card, "en", reverse=True)
        self.assertNotIn("deck hint", hint)
        self.assertNotIn("What does HTTP 404 mean?", hint)


class TestSkipNextCard(unittest.TestCase):
    def _session(self):
        cards = [flashdrill.Card(f"q{i}", f"a{i}") for i in range(3)]
        stats, daily = {}, {}
        session = app.SessionController(cards, stats, daily=daily)
        return session, stats, daily

    def test_skip_advances_without_grading(self):
        session, stats, daily = self._session()
        self.assertTrue(session.skip())
        self.assertEqual(session.index, 1)
        self.assertEqual(session.skipped, 1)
        self.assertEqual(session.reviewed, 0)
        self.assertEqual(stats, {})
        self.assertEqual(daily, {})
        self.assertFalse(session.revealed)

    def test_skip_to_finish_and_beyond(self):
        session, _, _ = self._session()
        for _ in range(3):
            self.assertTrue(session.skip())
        self.assertTrue(session.finished)
        self.assertFalse(session.skip())
        self.assertEqual(session.reviewed, 0)

    def test_hint_shown_then_reset_on_skip_and_grade(self):
        session, _, _ = self._session()
        text = session.show_hint("zh")
        self.assertTrue(text)
        self.assertTrue(session.hint_shown)
        self.assertFalse(session.revealed)  # answer stays hidden
        session.skip()
        self.assertFalse(session.hint_shown)
        session.show_hint("zh")
        session.reveal()
        session.grade(3)
        self.assertFalse(session.hint_shown)


class TestMobilePhotoInputs(unittest.TestCase):
    def test_camera_and_album_are_separate_inputs(self):
        html = (ROOT / "mobile" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="camera-file"', html)
        self.assertIn('capture="environment"', html)
        self.assertIn('id="album-file"', html)
        album = html.split('id="album-file"')[1].split(">")[0]
        self.assertNotIn("capture", album)  # gallery picker opens
        js = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
        self.assertIn('$("camera-file").addEventListener', js)
        self.assertIn('$("album-file").addEventListener', js)


if __name__ == "__main__":
    unittest.main()
