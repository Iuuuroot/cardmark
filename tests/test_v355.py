"""v3.5.5: adaptive Learn mode + timed Match game (desktop+mobile)."""
import random
import unittest
from datetime import date
from pathlib import Path

import flashdrill
_V = flashdrill.__version__
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)


def deck(n=8):
    return [Card(f"q{i}", f"a{i}") for i in range(n)]


class MasteryTests(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(flashdrill.mastery_level(None), 0)
        self.assertEqual(flashdrill.mastery_level({}), 0)
        self.assertEqual(flashdrill.mastery_level(
            {"right": 0, "wrong": 2, "reps": 0}), 1)
        self.assertEqual(flashdrill.mastery_level(
            {"right": 3, "wrong": 1, "reps": 1}), 2)
        self.assertEqual(flashdrill.mastery_level(
            {"right": 9, "wrong": 1, "reps": 4}), 3)
        # High accuracy but reps reset by a recent Again: not mastered.
        self.assertEqual(flashdrill.mastery_level(
            {"right": 9, "wrong": 1, "reps": 0}), 1)

    def test_corrupt_record_never_crashes(self):
        self.assertEqual(flashdrill.mastery_level(
            {"right": "x", "wrong": None, "reps": "y"}), 0)
        self.assertEqual(flashdrill.mastery_level(
            {"right": -3, "wrong": -1, "reps": -2}), 0)


class LearnQueueTests(unittest.TestCase):
    def test_weakest_first_mastered_last(self):
        cards = deck()
        stats = {cards[0].id: {"right": 9, "wrong": 1, "reps": 4,
                               "due": "2999-01-01"}}
        queue = flashdrill.learn_queue(cards, stats, today=TODAY)
        self.assertEqual([c.question for c in queue],
                         [f"q{i}" for i in range(1, 8)] + ["q0"])

    def test_due_before_not_due_and_accuracy_order(self):
        cards = deck(4)
        stats = {
            cards[0].id: {"right": 1, "wrong": 3, "reps": 0,
                          "due": "2999-01-01"},   # weak, not due
            cards[1].id: {"right": 1, "wrong": 3, "reps": 0,
                          "due": "2026-12-01"},   # weak, due
            cards[2].id: {"right": 3, "wrong": 1, "reps": 0,
                          "due": "2026-12-01"},   # stronger, due
        }
        queue = flashdrill.learn_queue(cards, stats, today=TODAY)
        # unseen q3 (level 0) first, then due weak, due stronger,
        # then not-due weak.
        self.assertEqual([c.question for c in queue],
                         ["q3", "q1", "q2", "q0"])

    def test_limit_dedupe_and_photo_only_sits_out(self):
        cards = deck(30)
        cards.append(cards[0])  # duplicate id
        cards.append(Card("![cat](assets/cat.jpg)", "貓"))
        cards.append(Card("q-photo", "![x](assets/x.png)"))
        queue = flashdrill.learn_queue(cards, {}, today=TODAY)
        self.assertEqual(len(queue), flashdrill.LEARN_ROUND_SIZE)
        ids = [c.id for c in queue]
        self.assertEqual(len(ids), len(set(ids)))


class LearnSessionTests(unittest.TestCase):
    def test_adaptive_flow_and_grades(self):
        cards = deck()
        session = flashdrill.LearnSession(cards[:3], pool=cards)
        events = []
        n = 0
        while not session.done and n < 30:
            n += 1
            # Miss q0 once, then answer everything right.
            ok = not (session.current.question == "q0" and n == 1)
            events.append(session.answer(ok))
        self.assertTrue(session.done)
        self.assertEqual(session.mastered_count, 3)
        self.assertEqual(session.progress, 1.0)
        grades = {e["card"].question: e["grade"]
                  for e in events if e["mastered_now"]}
        self.assertEqual(grades, {"q0": 2, "q1": 3, "q2": 3})
        # Grade is offered exactly once per card (at mastery).
        self.assertEqual(
            sum(1 for e in events if e["grade"] is not None), 3)
        report = session.report()
        self.assertEqual(report["attempts"], 7)
        self.assertEqual(report["correct_attempts"], 6)
        self.assertAlmostEqual(report["accuracy"], 6 / 7)
        self.assertEqual(report["still_learning"], [])
        self.assertIsNone(session.answer(True))  # done: no-op

    def test_wrong_drops_level_and_returns_soon(self):
        cards = deck(6)
        session = flashdrill.LearnSession(cards, pool=cards)
        first = session.current
        session.answer(True)               # level 1, returns later
        self.assertEqual(session.level_of(first), 1)
        self.assertIsNot(session.current, first)
        # Answer others right until first returns, then miss it.
        guard = 0
        while session.current is not first and guard < 20:
            session.answer(True)
            guard += 1
        self.assertIs(session.current, first)
        event = session.answer(False)
        self.assertEqual(event["level"], 0)
        self.assertEqual(session.level_of(first), 0)
        # Wrong card comes back within the next 3 questions.
        upcoming = []
        for _ in range(3):
            upcoming.append(session.current)
            session.answer(True)
        self.assertIn(first, upcoming)

    def test_question_levels_reverse(self):
        cards = deck()
        session = flashdrill.LearnSession(cards[:2], pool=cards)
        q = session.question(random.Random(1))
        self.assertFalse(q["reverse"])
        self.assertEqual(q["prompt"], q["card"].question)
        self.assertEqual(q["options"][q["correct_index"]],
                         q["card"].answer)
        session.answer(True)
        session.answer(True)  # other card level 1 too
        q2 = session.question(random.Random(1))
        self.assertTrue(q2["reverse"])
        self.assertEqual(q2["prompt"], q2["card"].answer)
        self.assertEqual(q2["options"][q2["correct_index"]],
                         q2["card"].question)

    def test_single_card_and_empty(self):
        cards = deck(2)
        session = flashdrill.LearnSession(cards[:1], pool=cards)
        session.answer(False)  # re-queues itself, never crashes
        self.assertFalse(session.done)
        session.answer(True)
        session.answer(True)
        self.assertTrue(session.done)
        empty = flashdrill.LearnSession([], pool=cards)
        self.assertTrue(empty.done)
        self.assertIsNone(empty.question())
        self.assertEqual(empty.report()["accuracy"], 0.0)

    def test_clock_injected_elapsed(self):
        ticks = iter([100.0, 165.0, 165.0])
        cards = deck(2)
        session = flashdrill.LearnSession(
            cards[:1], pool=cards, clock=lambda: next(ticks))
        session.answer(True)
        session.answer(True)
        self.assertEqual(session.report()["elapsed_text"], "1m 05s")


class MatchTests(unittest.TestCase):
    def test_board_pairs_unique_tiles(self):
        board = flashdrill.match_board(deck(10), rng=random.Random(3))
        self.assertEqual(board["pairs"], flashdrill.MATCH_PAIRS)
        self.assertEqual(len(board["tiles"]), 12)
        kinds = {}
        for tile in board["tiles"]:
            kinds.setdefault(tile["card_id"], []).append(tile["kind"])
        self.assertTrue(all(sorted(v) == ["a", "q"]
                            for v in kinds.values()))

    def test_board_filters_long_and_duplicate_text(self):
        cards = [Card("q1", "same"), Card("q2", "same"),
                 Card("q3", "x" * 200), Card("same", "a4"),
                 Card("q5", "a5"), Card("q6", "a6")]
        board = flashdrill.match_board(cards, rng=random.Random(0))
        # q2 duplicate answer, q3 too long; "same" question collides
        # with q1's answer tile (v3.7.2 ambiguity filter), so only
        # q1/q5/q6 remain.
        self.assertEqual(board["pairs"], 3)
        texts = [t["text"] for t in board["tiles"]]
        self.assertEqual(texts.count("same"), 1)  # only q1's answer

    def test_game_flow_mistakes_and_report(self):
        ticks = iter([0.0, 42.5, 42.5])
        game = flashdrill.MatchGame(deck(8), pairs=3,
                                    rng=random.Random(2),
                                    clock=lambda: next(ticks))
        first, second = game.cards[0], game.cards[1]
        self.assertEqual(game.pick(first.id + ":q")["result"],
                         "selected")
        self.assertEqual(game.pick(first.id + ":q")["result"],
                         "deselected")
        game.pick(first.id + ":q")
        wrong = game.pick(second.id + ":a")
        self.assertEqual(wrong["result"], "wrong")
        self.assertEqual(game.mistakes, 1)
        self.assertEqual(game.pick("nope")["result"], "ignored")
        for card in list(game.cards):
            game.pick(card.id + ":q")
            event = game.pick(card.id + ":a")
            self.assertEqual(event["result"], "matched")
        self.assertTrue(game.done)
        self.assertEqual(game.pick(first.id + ":q")["result"],
                         "ignored")
        report = game.report()
        self.assertEqual(report["matched"], 3)
        self.assertEqual(report["attempts"], 4)
        self.assertEqual(report["elapsed_text"], "0:42.5")
        self.assertEqual(report["score"], 300 - 15 - 42)

    def test_too_few_cards(self):
        game = flashdrill.MatchGame(deck(1), rng=random.Random(0))
        self.assertEqual(game.pairs, 1)
        self.assertFalse(game.done)
        empty = flashdrill.MatchGame([], rng=random.Random(0))
        self.assertEqual(empty.pairs, 0)
        self.assertFalse(empty.done)


class UiContractTests(unittest.TestCase):
    """Desktop + mobile wiring, Apple motion, reveal rule intact."""

    @classmethod
    def setUpClass(cls):
        cls.app = (ROOT / "flashdrill_app.py").read_text(
            encoding="utf-8")
        cls.js = (ROOT / "mobile" / "app.js").read_text(
            encoding="utf-8")
        cls.html = (ROOT / "mobile" / "index.html").read_text(
            encoding="utf-8")
        cls.css = (ROOT / "mobile" / "style.css").read_text(
            encoding="utf-8")

    def test_desktop_buttons_and_methods(self):
        for token in ("self.btn_learn", "self.btn_match",
                      "def _toggle_learn", "def _start_learn",
                      "def _commit_learn", "def _finish_learn",
                      "def _open_match", "def _pick_match_tile",
                      "def _finish_match", "match_best_",
                      "def _set_option_actions",
                      '"learn": "學習模式"', '"match": "配對遊戲"',
                      '"learn": "Learn"', '"match": "Match"'):
            self.assertIn(token, self.app)

    def test_desktop_learn_records_sm2_once_at_mastery(self):
        commit = self.app.split("def _commit_learn", 1)[1] \
            .split("def _finish_learn", 1)[0]
        self.assertIn('event["grade"]', commit)
        self.assertIn("schedule_update", commit)
        self.assertIn("record_review_day", commit)

    def test_mobile_buttons_and_overlay(self):
        for token in ('id="learn-mode"', 'id="match-mode"',
                      'id="match-page"', 'id="match-grid"',
                      'id="learn-bar"'):
            self.assertIn(token, self.html)
        for token in ("function startLearn", "function commitLearn",
                      "function finishLearn", "function openMatch",
                      "function pickMatchTile", "function finishMatch",
                      "createLearnSession", "createMatchGame",
                      "learnMode: \"學習模式\"",
                      "matchMode: \"配對遊戲\""):
            self.assertIn(token, self.js)

    def test_apple_motion_tokens(self):
        block = self.css.split("v3.5.5: Learn + Match", 1)[1]
        self.assertIn("cubic-bezier(.34,1.56,.64,1)", block)  # spring
        self.assertIn("backdrop-filter:var(--glass-blur)", block)     # glass
        self.assertIn(".match-tile:active{transform:scale(.94)",
                      block)
        self.assertIn("@keyframes tile-shake", block)
        self.assertIn("prefers-reduced-motion", block)
        self.assertIn("border-radius:24px", block)

    def test_card_tap_still_inert(self):
        # The flashcard itself must not gain press/flip animation.
        self.assertNotIn("#card:active", self.css)
        self.assertIn("ONLY this button reveals", self.js)

    def test_version(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        sw = (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8")
        self.assertIn(f"cardmark-v{_V}", sw)
        self.assertIn(f'app_version: "{_V}"', self.js)


if __name__ == "__main__":
    unittest.main()
