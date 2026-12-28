"""v3.5.7: Test generator + Blocks game (desktop+mobile)."""
import random
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

import flashdrill
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)


def deck(n=12):
    return [Card(f"題目{i}", f"answer{i}") for i in range(n)]


def answer_correctly(session):
    item = session.current
    if item["kind"] == "written":
        return session.answer(item["correct"])
    if item["kind"] == "truefalse":
        return session.answer(item["is_true"])
    return session.answer(item["correct_index"])


def answer_wrongly(session):
    item = session.current
    if item["kind"] == "written":
        return session.answer("definitely wrong")
    if item["kind"] == "truefalse":
        return session.answer(not item["is_true"])
    wrong = next(i for i in range(len(item["options"]))
                 if i != item["correct_index"])
    return session.answer(wrong)


class TestConfigTests(unittest.TestCase):
    def test_clean_kinds(self):
        self.assertEqual(flashdrill.clean_test_kinds(None),
                         list(flashdrill.TEST_KINDS))
        self.assertEqual(
            flashdrill.clean_test_kinds(
                ["written", "choice", "choice", "bogus"]),
            ["choice", "written"])  # canonical order, deduped
        self.assertEqual(flashdrill.clean_test_kinds("matching"),
                         ["matching"])
        self.assertEqual(flashdrill.clean_test_kinds([]), [])
        self.assertEqual(flashdrill.clean_test_kinds(["nope"]), [])

    def test_clean_count(self):
        self.assertEqual(flashdrill.clean_test_count(0), 1)
        self.assertEqual(flashdrill.clean_test_count(999),
                         flashdrill.TEST_MAX_COUNT)
        self.assertEqual(flashdrill.clean_test_count("junk"),
                         flashdrill.TEST_DEFAULT_COUNT)
        self.assertEqual(flashdrill.clean_test_count(None),
                         flashdrill.TEST_DEFAULT_COUNT)


class TestPaperTests(unittest.TestCase):
    def test_mixed_paper_balanced_and_unique(self):
        paper = flashdrill.build_test_paper(
            deck(), count=8, rng=random.Random(7))
        self.assertEqual(len(paper), 8)
        self.assertEqual(Counter(i["kind"] for i in paper),
                         {k: 2 for k in flashdrill.TEST_KINDS})
        self.assertEqual(len({i["card"].id for i in paper}), 8)

    def test_count_and_kind_subset(self):
        paper = flashdrill.build_test_paper(
            deck(), count=5, kinds=["written"],
            rng=random.Random(1))
        self.assertEqual([i["kind"] for i in paper], ["written"] * 5)
        paper = flashdrill.build_test_paper(
            deck(3), count=20, kinds=["choice", "truefalse"],
            rng=random.Random(1))
        self.assertEqual(len(paper), 3)  # never repeats a card
        self.assertTrue(all(i["kind"] in ("choice", "truefalse")
                            for i in paper))

    def test_empty_inputs(self):
        self.assertEqual(flashdrill.build_test_paper([]), [])
        self.assertEqual(
            flashdrill.build_test_paper(deck(), kinds=[]), [])
        self.assertEqual(
            flashdrill.build_test_paper(deck(), kinds=["bogus"]), [])

    def test_one_card_deck(self):
        one = deck(1)
        # Choice/matching need a distractor: no paper, no crash.
        self.assertEqual(flashdrill.build_test_paper(
            one, kinds=["choice"]), [])
        self.assertEqual(flashdrill.build_test_paper(
            one, kinds=["matching"]), [])
        # Written/true-false still work with a single card.
        paper = flashdrill.build_test_paper(
            one, count=5, rng=random.Random(3))
        self.assertEqual(len(paper), 1)
        self.assertIn(paper[0]["kind"], ("written", "truefalse"))
        counts = flashdrill.test_kind_counts(one)
        self.assertEqual(counts, {"choice": 0, "truefalse": 1,
                                  "matching": 0, "written": 1})

    def test_long_and_photo_cards_sit_out(self):
        cards = deck(6) + [
            Card("photo", "![x](assets/x.png)"),
            Card("huge", "y" * 120),
            Card("same", "same"),
        ]
        paper = flashdrill.build_test_paper(
            cards, count=20, rng=random.Random(5))
        questions = {i["card"].question for i in paper}
        self.assertNotIn("photo", questions)
        self.assertNotIn("same", questions)
        # A 120-char answer can still be a true/false statement,
        # but never written/matching.
        for item in paper:
            if item["card"].question == "huge":
                self.assertIn(item["kind"], ("choice", "truefalse"))

    def test_choice_and_matching_options(self):
        paper = flashdrill.build_test_paper(
            deck(), count=12, kinds=["choice", "matching"],
            rng=random.Random(11))
        matching_answers = {i["correct"] for i in paper
                            if i["kind"] == "matching"}
        for item in paper:
            self.assertEqual(
                item["options"][item["correct_index"]],
                item["correct"])
            self.assertEqual(len(item["options"]),
                             len(set(item["options"])))
            self.assertGreaterEqual(len(item["options"]), 2)
            self.assertLessEqual(len(item["options"]), 4)
            if item["kind"] == "matching":
                # Options are drawn from the matching set first.
                from_set = [o for o in item["options"]
                            if o in matching_answers]
                self.assertGreaterEqual(len(from_set), 2)

    def test_truefalse_statement(self):
        paper = flashdrill.build_test_paper(
            deck(), count=12, kinds=["truefalse"],
            rng=random.Random(13))
        for item in paper:
            self.assertEqual(item["options"], [True, False])
            if item["is_true"]:
                self.assertEqual(item["statement"], item["correct"])
                self.assertEqual(item["correct_index"], 0)
            else:
                self.assertNotEqual(
                    flashdrill.normalize_answer(item["statement"]),
                    flashdrill.normalize_answer(item["correct"]))
                self.assertEqual(item["correct_index"], 1)

    def test_pool_supplies_distractors(self):
        # Filtered source (2 cards) + whole-deck pool: choice works
        # with full options even though the source is tiny.
        paper = flashdrill.build_test_paper(
            deck(2), count=2, kinds=["choice"], pool=deck(10),
            rng=random.Random(2))
        self.assertEqual(len(paper), 2)
        self.assertTrue(all(len(i["options"]) == 4 for i in paper))


class TestSessionTests(unittest.TestCase):
    def test_full_flow_and_report(self):
        paper = flashdrill.build_test_paper(
            deck(), count=8, rng=random.Random(7))
        session = flashdrill.TestSession(paper)
        events = []
        for step in range(8):
            if step % 2 == 0:
                events.append(answer_correctly(session))
            else:
                events.append(answer_wrongly(session))
        self.assertTrue(session.done)
        self.assertIsNone(session.answer(0))
        self.assertEqual([e["grade"] for e in events],
                         [3, 1, 3, 1, 3, 1, 3, 1])
        report = session.report()
        self.assertEqual(report["total"], 8)
        self.assertEqual(report["answered"], 8)
        self.assertEqual(report["correct"], 4)
        self.assertEqual(report["score"], 50)
        self.assertEqual(report["accuracy"], 0.5)
        self.assertEqual(
            sum(d["total"] for d in report["by_kind"].values()), 8)
        self.assertEqual(
            sum(d["correct"] for d in report["by_kind"].values()), 4)
        self.assertEqual(len(report["items"]), 8)
        self.assertEqual(len(report["missed_cards"]), 4)
        for record in report["items"]:
            self.assertIn("given", record)
            self.assertTrue(record["correct_answer"])
            self.assertTrue(record["prompt"])

    def test_written_tolerant_and_empty_ignored(self):
        paper = flashdrill.build_test_paper(
            [Card("法國首都", "Paris"), Card("蘋果", "apple")],
            count=2, kinds=["written"], rng=random.Random(1))
        session = flashdrill.TestSession(paper)
        event = session.answer("   ")
        self.assertEqual(event["result"], "empty")
        self.assertIsNone(event["grade"])
        self.assertEqual(session.answered, 0)  # did not advance
        first = session.current["correct"]
        event = session.answer(" " + first.upper() + ". ")
        self.assertTrue(event["correct"])  # tolerant checking
        # Near-miss spelling is wrong in a test (no retry round).
        second = session.current["correct"]
        near = second[:-1] + ("x" if second[-1] != "x" else "y")
        event = session.answer(near)
        self.assertFalse(event["correct"])
        self.assertEqual(event["grade"], 1)

    def test_invalid_option_index_is_wrong_not_crash(self):
        paper = flashdrill.build_test_paper(
            deck(), count=1, kinds=["choice"], rng=random.Random(1))
        session = flashdrill.TestSession(paper)
        event = session.answer(99)
        self.assertFalse(event["correct"])
        self.assertEqual(event["given"], "")

    def test_sm2_recorded_once_per_item(self):
        paper = flashdrill.build_test_paper(
            deck(), count=8, rng=random.Random(7))
        session = flashdrill.TestSession(paper)
        stats, daily = {}, {}
        while not session.done:
            event = answer_correctly(session) \
                if session.answered % 2 == 0 \
                else answer_wrongly(session)
            if event["grade"]:
                rec = stats.setdefault(event["card"].id,
                                       {"right": 0, "wrong": 0})
                flashdrill.sm2_update(rec, event["grade"],
                                      today=TODAY)
                flashdrill.record_review_day(daily, event["grade"],
                                             today=TODAY)
        self.assertEqual(len(stats), 8)
        self.assertEqual(daily[TODAY.isoformat()]["reviewed"], 8)
        self.assertEqual(
            sum(r["right"] + r["wrong"] for r in stats.values()), 8)

    def test_empty_session_report(self):
        session = flashdrill.TestSession([])
        self.assertTrue(session.done)
        self.assertIsNone(session.current)
        report = session.report()
        self.assertEqual(report["score"], 0)
        self.assertEqual(report["missed_cards"], [])


class BlocksTests(unittest.TestCase):
    def test_pool_eligibility(self):
        cards = deck(4) + [
            Card("photo", "![x](assets/x.png)"),
            Card("long", "x" * (flashdrill.BLOCKS_MAX_ANSWER + 1)),
            Card("q" * (flashdrill.BLOCKS_MAX_QUESTION + 1), "ok"),
            Card("same", "same"),
        ]
        pool = flashdrill.blocks_pool(cards)
        self.assertEqual(len(pool), 4)
        self.assertEqual(flashdrill.blocks_pool([]), [])

    def test_clear_points_and_streak(self):
        game = flashdrill.BlocksGame(deck(), rng=random.Random(2))
        first = game.current
        event = game.submit(first.answer.upper() + "!")
        self.assertEqual(event["result"], "cleared")
        self.assertEqual(event["points"], 150)  # top of the field
        self.assertEqual(game.score, 150)
        self.assertEqual(game.streak, 1)
        self.assertIsNot(game.current, first)
        # Near miss keeps the streak; wrong breaks it; empty ignored.
        answer = game.current.answer
        near = answer[:-1] + ("x" if answer[-1] != "x" else "y")
        if flashdrill.check_typed_answer(
                near, answer)["result"] == "near":
            self.assertEqual(game.submit(near)["result"], "near")
            self.assertEqual(game.streak, 1)
        self.assertEqual(game.submit("")["result"], "empty")
        self.assertEqual(game.submit("zzzzzz")["result"], "wrong")
        self.assertEqual(game.streak, 0)
        self.assertEqual(game.lives, flashdrill.BLOCKS_LIVES)

    def test_landing_costs_life_and_game_over(self):
        game = flashdrill.BlocksGame(deck(), rng=random.Random(2),
                                     lives=2)
        event = game.tick(100)
        self.assertEqual(event["result"], "landed")
        self.assertEqual(game.lives, 1)
        self.assertEqual(game.missed, 1)
        self.assertTrue(event["expected"])
        event = game.tick(100)
        self.assertEqual(event["result"], "game_over")
        self.assertTrue(game.done)
        self.assertIsNone(game.current)
        self.assertEqual(game.submit("answer0")["result"], "done")
        self.assertEqual(game.tick(1)["result"], "done")
        report = game.report()
        self.assertEqual(report["missed"], 2)
        self.assertEqual(report["accuracy"], 0.0)

    def test_speed_rises_with_level(self):
        game = flashdrill.BlocksGame(deck(20), rng=random.Random(4))
        start_speed = game.speed
        for _ in range(5):
            game.submit(game.current.answer)
        self.assertEqual(game.level, 2)
        self.assertGreater(game.speed, start_speed)
        for _ in range(200):
            if game.done:
                break
            game.submit(game.current.answer)
        self.assertLessEqual(game.speed,
                             flashdrill.BlocksGame.MAX_SPEED)

    def test_no_immediate_repeat_and_one_card_pool(self):
        game = flashdrill.BlocksGame(deck(3), rng=random.Random(9))
        last = None
        for _ in range(30):
            self.assertNotEqual(game.current.id, last)
            last = game.current.id
            game.submit(game.current.answer)
        one = flashdrill.BlocksGame(deck(1), rng=random.Random(1))
        self.assertFalse(one.done)
        self.assertEqual(
            one.submit(one.current.answer)["result"], "cleared")
        self.assertEqual(one.current.question, "題目0")  # reshuffles

    def test_empty_pool_is_done_not_crash(self):
        game = flashdrill.BlocksGame([])
        self.assertTrue(game.done)
        self.assertEqual(game.tick(1)["result"], "done")
        self.assertEqual(game.submit("x")["result"], "done")
        self.assertEqual(game.report()["pool"], 0)

    def test_partial_fall_and_height_bonus(self):
        game = flashdrill.BlocksGame(deck(), rng=random.Random(2))
        event = game.tick(1.0)
        self.assertEqual(event["result"], "falling")
        self.assertGreater(game.y, 0)
        self.assertLess(game.y, 1)
        cleared = game.submit(game.current.answer)
        self.assertLess(cleared["points"], 150)  # lower = fewer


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
        for token in ("self.btn_test", "self.btn_blocks",
                      "def _open_test_dialog", "def _start_test",
                      "def _show_test_item",
                      "def _commit_test_choice",
                      "def _submit_test_written",
                      "def _finish_test", "def _open_blocks",
                      "def _blocks_tick", "def _submit_blocks",
                      "def _finish_blocks", "def _close_blocks",
                      "flashdrill.build_test_paper",
                      "flashdrill.TestSession",
                      "flashdrill.BlocksGame",
                      '"test": "測驗"', '"blocks": "方塊遊戲"',
                      '"test": "Test"', '"blocks": "Blocks"',
                      '"test": "doc"', '"blocks": "stack"',
                      "practice2_row = row(panel)"):
            self.assertIn(token, self.app)

    def test_desktop_test_records_sm2_once_blocks_never(self):
        record = self.app.split("def _record_test_grade", 1)[1] \
            .split("def _commit_test_choice", 1)[0]
        self.assertIn("sm2_update", record)
        self.assertIn("record_review_day", record)
        blocks = self.app.split("def _open_blocks", 1)[1] \
            .split("# -- v3.5.5: timed Match game", 1)[0]
        self.assertNotIn("sm2_update", blocks)
        self.assertNotIn("record_review_day", blocks)
        self.assertIn('"blocks_best"', blocks)  # best score local

    def test_mobile_buttons_sheets_and_page(self):
        for token in ('id="test-mode"', 'id="blocks-mode"',
                      'id="test-sheet"', 'id="test-count"',
                      'id="test-kind-grid"', 'id="test-start"',
                      'id="test-report-sheet"', 'id="test-review"',
                      'id="test-review-missed"', 'id="test-again"',
                      'id="blocks-page"', 'id="blocks-field"',
                      'id="blocks-block"', 'id="blocks-input"',
                      'id="blocks-submit"', 'id="test-bar"'):
            self.assertIn(token, self.html)
        for token in ("function openTestSheet",
                      "function startTest",
                      "function commitTestChoice",
                      "function submitTestWritten",
                      "function finishTest",
                      "function openBlocks",
                      "function submitBlocks",
                      "function finishBlocks",
                      "buildTestPaper", "createTestSession",
                      "createBlocksGame", "blocksBest",
                      'testMode: "測驗"', 'blocksMode: "方塊遊戲"',
                      "recordMastered(event.card, event.grade)"):
            self.assertIn(token, self.js)
        blocks = self.js.split("function openBlocks", 1)[1] \
            .split("function startExam", 1)[0]
        self.assertNotIn("sm2Update", blocks)
        self.assertNotIn("recordMastered", blocks)

    def test_apple_motion_tokens(self):
        block = self.css.split("v3.5.7: Test generator", 1)[1]
        self.assertIn("backdrop-filter:var(--glass-blur)", block)  # glass
        self.assertIn("border-radius:28px", block)          # radius
        self.assertIn(".test-kind:active{transform:scale(.955)",
                      block)                                # press
        self.assertIn("var(--spring", block)                # spring
        self.assertIn("prefers-reduced-motion", block)
        self.assertIn(".blocks-block.danger", block)

    def test_card_tap_still_inert_and_test_guards(self):
        self.assertNotIn("#card:active", self.css)
        self.assertIn("ONLY this button reveals", self.js)
        reveal = self.app.split("def _reveal", 1)[1] \
            .split("def _show_hint", 1)[0]
        self.assertIn(
            'self.practice_kind in ("write", "spell", "dictation", "test")',
            reveal)
        self.assertIn('practiceKind === "test"', self.js)
        # Rapid taps / mode switches during feedback are ignored.
        self.assertIn("self.test is not session", self.app)
        self.assertIn("test !== sessionAtAnswer", self.js)
        self.assertIn("self._test_busy", self.app)
        self.assertIn("testBusy", self.js)

    def test_regression_guards(self):
        # Theme rebuild drops Test/Blocks dialogs + Blocks timer,
        # keeps a Test written row; dialogs are in-app sheets.
        rebuild = self.app.split("def _rebuild_ui", 1)[1] \
            .split("def _on_language", 1)[0]
        self.assertIn('"_test_dialog"', rebuild)
        self.assertIn('"_blocks_dialog"', rebuild)
        self.assertIn("_blocks_after", rebuild)
        self.assertIn('self.practice_kind == "test"', rebuild)
        self.assertIn("_sheet_dialog(\n            \"test_title\"",
                      self.app)
        self.assertIn("_sheet_dialog(\n            \"blocks_title\"",
                      self.app)
        # No native menus/selects for the new UI.
        self.assertNotIn("<select", self.html)

    def test_version(self):
        self.assertEqual(flashdrill.__version__, "3.10.11")
        sw = (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8")
        self.assertIn("cardmark-v3.10.11", sw)
        self.assertIn('app_version: "3.10.11"', self.js)
        changelog = (ROOT / "CHANGELOG.md").read_text(
            encoding="utf-8")
        self.assertIn("## [3.5.7]", changelog)
        self.assertIn("測驗產生器", changelog)
        self.assertIn("方塊遊戲", changelog)
        for workflow in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github" / "workflows" / workflow) \
                .read_text(encoding="utf-8")
            self.assertIn("v3.5.7", text, workflow)
            self.assertIn("測驗產生器", text, workflow)


if __name__ == "__main__":
    unittest.main()
