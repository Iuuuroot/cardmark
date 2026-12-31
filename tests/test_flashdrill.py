"""Unit tests for flashdrill. Run: python3 -m unittest discover -s tests -v"""

import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import flashdrill
from flashdrill import (
    Card,
    check_cards,
    export_cards,
    filter_cards,
    is_due,
    load_stats,
    normalize_answer,
    parse_grade,
    parse_text,
    save_stats,
    sm2_update,
)

TODAY = date(2026, 12, 25)


class ParserTests(unittest.TestCase):
    def test_basic_card(self):
        cards, issues = parse_text("Q: What is 2+2?\nA: 4\n")
        self.assertEqual(issues, [])
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].question, "What is 2+2?")
        self.assertEqual(cards[0].answer, "4")
        self.assertEqual(cards[0]["q"], "What is 2+2?")  # v1 dict access

    def test_prose_and_headings_ignored(self):
        text = "# Title\n\nSome intro prose.\n\nQ: One?\nA: 1\n\nTrailing notes here.\n"
        cards, _ = parse_text(text)
        self.assertEqual(len(cards), 1)

    def test_multiline_question_and_answer(self):
        text = ("Q: First line\nsecond line of the question?\n"
                "A: First part\nsecond part of the answer.\n")
        cards, _ = parse_text(text)
        self.assertIn("second line", cards[0].question)
        self.assertIn("second part", cards[0].answer)

    def test_code_block_answer_with_blank_lines(self):
        text = ("Q: Show a loop\n"
                "A:\n```python\nfor i in range(3):\n\n    print(i)\n```\n\n"
                "Q: Next?\nA: Yes\n")
        cards, issues = parse_text(text)
        self.assertEqual(issues, [])
        self.assertEqual(len(cards), 2)
        self.assertIn("for i in range(3):\n\n    print(i)", cards[0].answer)

    def test_unclosed_fence_reported(self):
        _, issues = parse_text("Q: X?\nA:\n```python\nprint(1)\n", "deck.md")
        self.assertTrue(any("unclosed code fence" in i.message for i in issues))
        self.assertEqual(issues[0].source, "deck.md")

    def test_missing_answer_reported_with_line(self):
        cards, issues = parse_text("# Deck\n\nQ: No answer here?\n", "deck.md")
        self.assertEqual(cards, [])
        self.assertEqual(len(issues), 1)
        self.assertIn("missing answer", issues[0].message)
        self.assertEqual(issues[0].line, 3)

    def test_inline_and_tags_line(self):
        text = "Q: Capital of Japan? #geography #asia\nA: Tokyo\nTags: capitals, easy\n"
        cards, _ = parse_text(text)
        self.assertEqual(cards[0].question, "Capital of Japan?")
        self.assertEqual(cards[0].tags, ["asia", "capitals", "easy", "geography"])

    def test_cloze_becomes_answer(self):
        cards, _ = parse_text("Q: The capital of France is {{Paris}}.\n")
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].question, "The capital of France is [...].")
        self.assertEqual(cards[0].answer, "Paris")
        self.assertTrue(cards[0].cloze)

    def test_cloze_with_explicit_answer_keeps_answer(self):
        cards, _ = parse_text("Q: Water is {{H2O}}.\nA: Two hydrogen, one oxygen.\n")
        self.assertEqual(cards[0].answer, "Two hydrogen, one oxygen.")
        self.assertIn("[...]", cards[0].question)

    def test_multiple_cloze(self):
        cards, _ = parse_text("Q: {{Paris}} is in {{France}}.\n")
        self.assertEqual(cards[0].answer, "Paris; France")

    def test_blank_line_between_q_and_a(self):
        cards, _ = parse_text("Q: Spaced?\n\nA: Yes\n")
        self.assertEqual(len(cards), 1)


class DuplicateCheckTests(unittest.TestCase):
    def test_duplicate_detected(self):
        cards, issues = parse_text("Q: Same?\nA: 1\n\nQ: Same?\nA: 1\n", "d.md")
        problems = check_cards(cards, issues)
        self.assertEqual(len(problems), 1)
        self.assertIn("duplicate card", problems[0].message)
        self.assertEqual(problems[0].line, 4)

    def test_same_question_different_answer_is_duplicate_question(self):
        # v3.5: duplicate detection is by normalized question, so the
        # same question with a different answer is flagged too.
        cards, issues = parse_text("Q: Same?\nA: 1\n\nQ: Same?\nA: 2\n")
        problems = check_cards(cards, issues)
        self.assertEqual(len(problems), 1)
        self.assertIn("duplicate question", problems[0].message)


class SM2Tests(unittest.TestCase):
    def blank(self):
        return {"right": 0, "wrong": 0, "ease": 2.5, "interval": 0,
                "reps": 0, "due": None, "last_reviewed": None}

    def test_good_progression(self):
        # v3.7.6: progression happens across review days; a
        # same-day repeat no longer advances the schedule.
        rec = self.blank()
        sm2_update(rec, 3, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))
        self.assertEqual(rec["due"], (TODAY + timedelta(days=1)).isoformat())
        sm2_update(rec, 3, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))
        sm2_update(rec, 3, TODAY + timedelta(days=1))
        self.assertEqual((rec["reps"], rec["interval"]), (2, 6))
        sm2_update(rec, 3, TODAY + timedelta(days=7))
        self.assertEqual(rec["reps"], 3)
        self.assertEqual(rec["interval"], round(6 * 2.5))
        self.assertEqual(rec["right"], 4)

    def test_again_resets(self):
        rec = self.blank()
        sm2_update(rec, 3, TODAY)
        sm2_update(rec, 3, TODAY)
        sm2_update(rec, 1, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (0, 1))
        self.assertEqual(rec["wrong"], 1)
        self.assertLess(rec["ease"], 2.5)

    def test_easy_raises_ease_hard_lowers(self):
        easy, hard = self.blank(), self.blank()
        sm2_update(easy, 4, TODAY)
        sm2_update(hard, 2, TODAY)
        self.assertGreater(easy["ease"], 2.5)
        self.assertLess(hard["ease"], 2.5)
        self.assertEqual(hard["reps"], 1)

    def test_ease_floor(self):
        rec = self.blank()
        for _ in range(10):
            sm2_update(rec, 1, TODAY)
        self.assertGreaterEqual(rec["ease"], 1.3)

    def test_grade_aliases(self):
        self.assertEqual(parse_grade("y"), 3)
        self.assertEqual(parse_grade("n"), 1)
        self.assertEqual(parse_grade("4"), 4)
        self.assertIsNone(parse_grade("maybe"))


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            Card("Q1", "A1", ["python"]),
            Card("Q2", "A2", ["git"]),
            Card("Q3", "A3", ["python", "git"]),
        ]

    def test_tag_filter(self):
        result = filter_cards(self.cards, {}, tags=["python"])
        self.assertEqual([c.question for c in result], ["Q1", "Q3"])

    def test_multiple_tags_any_match(self):
        result = filter_cards(self.cards, {}, tags=["git", "python"])
        self.assertEqual(len(result), 3)

    def test_missed_only(self):
        stats = {self.cards[0].id: {"right": 0, "wrong": 2},
                 self.cards[1].id: {"right": 3, "wrong": 1}}
        result = filter_cards(self.cards, stats, missed_only=True)
        self.assertEqual([c.question for c in result], ["Q1"])

    def test_due_only(self):
        stats = {self.cards[0].id: {"due": "2026-12-20"},
                 self.cards[1].id: {"due": "2027-01-01"}}
        result = filter_cards(self.cards, stats, due_only=True, today=TODAY)
        # Q1 overdue, Q3 new (always due), Q2 not yet due.
        self.assertEqual([c.question for c in result], ["Q1", "Q3"])
        self.assertTrue(is_due(None, TODAY))


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.cards = [Card("What is 2+2?", "4", ["math"], "deck.md"),
                      Card("Multi\nline?", "Answer\nwith lines", [], "deck.md")]

    def test_csv_export(self):
        out = export_cards(self.cards, "csv")
        self.assertTrue(out.startswith("\ufeffquestion,answer,tags,source"))
        self.assertIn("What is 2+2?,4,math,deck.md", out)

    def test_anki_export(self):
        out = export_cards(self.cards, "anki")
        lines = out.strip().split("\n")
        self.assertEqual(lines[0], "#separator:tab")
        self.assertEqual(lines[2], "What is 2+2?\t4\tmath")
        self.assertEqual(lines[3], "Multi<br>line?\tAnswer<br>with lines")


class TypedAnswerTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize_answer("  Paris. "), "paris")
        self.assertEqual(normalize_answer("GIT   INIT!"), "git init")
        self.assertEqual(normalize_answer("don't"), "don t")
        self.assertNotEqual(normalize_answer("Paris"), normalize_answer("London"))


class StatsMigrationTests(unittest.TestCase):
    def test_v1_stats_migrate_to_card_id(self):
        card = Card("What is 2+2?", "4")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_text(json.dumps(
                {"What is 2+2?": {"right": 2, "wrong": 1}}), encoding="utf-8")
            stats = load_stats(path, [card])
            self.assertIn(card.id, stats)
            self.assertEqual(stats[card.id]["right"], 2)
            self.assertEqual(stats[card.id]["wrong"], 1)

    def test_v2_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            save_stats({"abc": {"right": 1}}, path)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["version"], 3)
            self.assertEqual(load_stats(path)["abc"]["right"], 1)


class CliTests(unittest.TestCase):
    def test_missing_file_exit_2(self):
        self.assertEqual(flashdrill.main(["no-such-deck.md"]), 2)

    def test_no_cards_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "empty.md"
            deck.write_text("# Just a heading\n", encoding="utf-8")
            self.assertEqual(flashdrill.main([str(deck)]), 1)

    def test_check_ok_and_bad(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.md"
            good.write_text("Q: A?\nA: B\n", encoding="utf-8")
            bad = Path(tmp) / "bad.md"
            bad.write_text("Q: A?\n", encoding="utf-8")
            self.assertEqual(flashdrill.main([str(good), "--check"]), 0)
            self.assertEqual(flashdrill.main([str(bad), "--check"]), 1)


if __name__ == "__main__":
    unittest.main()
