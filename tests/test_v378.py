"""v3.7.8 core residuals.

Covers: Spell near misses revealing the last letter turning
into the copy step (graded Again, answer shown); Learn grading
Again after two or more wrong answers; Blocks/Sprint/Learn
events carrying ``expected=""`` until the card is settled /
revealed; Anki export HTML-escaping fields and normalising
whitespace tags; CSV/Anki round-trip fidelity for ``#tag``
questions (a tags column makes the question literal, inline
tags still harvest without one); ``_match_parsed_cards``
matching in linear time with the old scan's exact choices; and
``_atomic_write_text`` preserving permission bits and
following symlinks instead of replacing them.
"""
import os
import random
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill
from flashdrill import Card


def deck(n=3):
    return [Card(f"q{i}", f"answer{i}") for i in range(n)]


class SpellNearCapTests(unittest.TestCase):
    def test_near_revealing_last_letter_becomes_copying(self):
        session = flashdrill.TypedSession(
            [Card("貓", "cat")], mode="spell")
        event = session.answer("cot")        # near: reveal 1/3
        self.assertEqual(event["result"], "near")
        self.assertEqual(event["phase"], "answering")
        self.assertEqual(event["expected"], "")
        event = session.answer("bat")        # near: reveal 2/3
        self.assertEqual(event["phase"], "answering")
        self.assertEqual(event["expected"], "")
        event = session.answer("cats")       # near: reveal 3/3
        self.assertEqual(event["result"], "near")
        self.assertEqual(event["phase"], "copying")
        self.assertEqual(session.phase, "copying")
        self.assertEqual(event["hint"]["masked"], "cat")
        # Fully revealed means the answer is shown, like the
        # wrong-to-copying transition.
        self.assertEqual(event["expected"], "cat")
        event = session.answer("cat")
        self.assertEqual(event["result"], "copy_correct")
        self.assertEqual(event["grade"], 1)   # copying: Again

    def test_near_and_wrong_mix_reaches_cap(self):
        session = flashdrill.TypedSession(
            [Card("貓", "cat")], mode="spell")
        session.answer("zzz")                 # wrong: reveal 1
        session.answer("cot")                 # near: reveal 2
        event = session.answer("bat")         # near: reveal 3
        self.assertEqual(event["phase"], "copying")
        self.assertEqual(session.answer("cat")["grade"], 1)

    def test_near_below_cap_still_grades_hard(self):
        session = flashdrill.TypedSession(
            [Card("蘋果", "apple")], mode="spell")
        event = session.answer("appel")
        self.assertEqual(event["result"], "near")
        self.assertEqual(event["phase"], "answering")
        self.assertEqual(event["expected"], "")
        self.assertEqual(session.answer("apple")["grade"], 2)

    def test_copy_wrong_after_near_cap_stays_copying(self):
        session = flashdrill.TypedSession(
            [Card("貓", "cat")], mode="spell")
        for typed in ("cot", "bat", "cats"):
            session.answer(typed)
        event = session.answer("cot")
        self.assertEqual(event["result"], "copy_wrong")
        self.assertEqual(event["expected"], "cat")
        self.assertEqual(session.answer("cat")["grade"], 1)


class LearnGradeAndExpectedTests(unittest.TestCase):
    def run_learn(self, wrong_first_card):
        cards = deck(3)
        session = flashdrill.LearnSession(cards, pool=cards)
        events = []
        wrongs_done = 0
        while not session.done:
            current = session.current
            if current.question == "q0" \
                    and wrongs_done < wrong_first_card:
                wrongs_done += 1
                events.append(session.answer(False))
            else:
                events.append(session.answer(True))
        return events

    def test_two_wrongs_grade_again(self):
        events = self.run_learn(2)
        mastered = {e["card"].question: e for e in events
                    if e["mastered_now"]}
        self.assertEqual(mastered["q0"]["grade"], 1)
        self.assertEqual(mastered["q1"]["grade"], 3)
        self.assertEqual(mastered["q2"]["grade"], 3)

    def test_one_wrong_grades_hard_none_grades_good(self):
        events = self.run_learn(1)
        mastered = {e["card"].question: e for e in events
                    if e["mastered_now"]}
        self.assertEqual(mastered["q0"]["grade"], 2)
        events = self.run_learn(0)
        self.assertTrue(all(e["grade"] == 3 for e in events
                            if e["mastered_now"]))

    def test_expected_blank_until_mastered(self):
        events = self.run_learn(2)
        for event in events:
            if event["mastered_now"]:
                # Mastered at level 1+ (reverse): the correct
                # side for the prompt just answered.
                self.assertEqual(event["expected"],
                                 event["card"].question)
            else:
                self.assertEqual(event["expected"], "")


class BlocksSprintExpectedTests(unittest.TestCase):
    def test_blocks_expected_only_when_settled(self):
        game = flashdrill.BlocksGame(
            [Card("q1", "apple"), Card("q2", "banana")],
            rng=random.Random(1))
        self.assertEqual(game.tick(0.01)["expected"], "")
        self.assertEqual(game.submit("")["expected"], "")
        near = game.submit(game.current.answer[:-1] + "x")
        self.assertIn(near["result"], ("near", "wrong"))
        self.assertEqual(near["expected"], "")
        wrong = game.submit("zzzzzz")
        self.assertEqual(wrong["result"], "wrong")
        self.assertEqual(wrong["expected"], "")
        cleared = game.submit(game.current.answer)
        self.assertEqual(cleared["result"], "cleared")
        self.assertEqual(cleared["expected"],
                         cleared["card"].answer)

    def test_blocks_landed_and_game_over_reveal(self):
        game = flashdrill.BlocksGame(
            [Card("q1", "apple")], lives=2)
        landed = game.tick(100)
        self.assertEqual(landed["result"], "landed")
        self.assertEqual(landed["expected"], "apple")
        over = game.tick(100)
        self.assertEqual(over["result"], "game_over")
        self.assertEqual(over["expected"], "apple")
        self.assertEqual(game.submit("apple")["expected"], "")
        self.assertEqual(game.tick(1)["expected"], "")

    def test_sprint_expected_only_when_settled(self):
        game = flashdrill.SprintGame(
            [Card("q1", "apple"), Card("q2", "banana")],
            rng=random.Random(1))
        self.assertEqual(game.submit("")["expected"], "")
        skipped = game.skip()
        self.assertEqual(skipped["expected"],
                         skipped["card"].answer)
        wrong = game.submit("zzzzzz")
        self.assertEqual(wrong["result"], "wrong")
        self.assertEqual(wrong["expected"], wrong["card"].answer)
        correct = game.submit(game.current.answer)
        self.assertEqual(correct["result"], "correct")
        self.assertEqual(correct["expected"],
                         correct["card"].answer)


class AnkiExportTests(unittest.TestCase):
    def test_fields_html_escaped(self):
        cards = [Card("a<b>c & <b>x</b>", "1 < 2 & 3 > 2\nnext",
                      tags=["t"])]
        out = flashdrill.export_cards(cards, "anki")
        self.assertEqual(
            out,
            "#separator:tab\n#html:true\n"
            "a&lt;b&gt;c &amp; &lt;b&gt;x&lt;/b&gt;\t"
            "1 &lt; 2 &amp; 3 &gt; 2<br>next\tt\n")
        back, warnings = flashdrill.parse_import_text(
            out, fmt="anki")
        self.assertEqual(warnings, [])
        self.assertEqual(back[0].question, cards[0].question)
        self.assertEqual(back[0].answer, cards[0].answer)

    def test_literal_entities_and_br_round_trip(self):
        cards = [Card("fish &amp; chips", "use <br> here")]
        out = flashdrill.export_cards(cards, "anki")
        back, _ = flashdrill.parse_import_text(out, fmt="anki")
        self.assertEqual(
            (back[0].question, back[0].answer),
            ("fish &amp; chips", "use <br> here"))

    def test_whitespace_tags_become_one_tag(self):
        cards = [Card("question text", "answer text",
                      tags=["my tag", "two  words", "x",
                            "my tag", "  ", "#hash tag"])]
        out = flashdrill.export_cards(cards, "anki")
        self.assertEqual(
            out.rstrip("\n").split("\t")[2],
            "my_tag two_words x hash_tag")
        back, _ = flashdrill.parse_import_text(out, fmt="anki")
        self.assertEqual(back[0].tags,
                         ["hash_tag", "my_tag", "two_words", "x"])
        # CSV uses the same normalised tags, ;-joined.
        csv_out = flashdrill.export_cards(cards, "csv")
        self.assertIn("my_tag;two_words;x;hash_tag", csv_out)
        back, _ = flashdrill.parse_import_text(csv_out, fmt="csv")
        self.assertEqual(back[0].tags,
                         ["hash_tag", "my_tag", "two_words", "x"])


class HashTagRoundTripTests(unittest.TestCase):
    CARDS = [
        Card("apple #fruit", "蘋果", tags=["food"], hint="red"),
        Card("什麼是光合作用 #生物", "植物製造養分"),
        Card("#tag question", "ans", tags=["x"]),
        Card("line1 #fruit\nsecond line", "ans2"),
    ]

    def test_csv_anki_round_trip_keeps_hash_tag_question(self):
        for fmt in ("csv", "anki"):
            with self.subTest(fmt=fmt):
                out = flashdrill.export_cards(self.CARDS, fmt)
                back, warnings = flashdrill.parse_import_text(
                    out, fmt=fmt)
                self.assertEqual(warnings, [])
                self.assertEqual(
                    [(c.question, c.answer) for c in back],
                    [(c.question, c.answer) for c in self.CARDS])
                self.assertEqual(back[0].tags, ["food"])
                self.assertEqual(back[1].tags, [])
        # Hint survives CSV (Anki has no hint column).
        back, _ = flashdrill.parse_import_text(
            flashdrill.export_cards(self.CARDS, "csv"), fmt="csv")
        self.assertEqual(back[0].hint, "red")

    def test_inline_tags_still_harvest_without_tags_column(self):
        cards, _ = flashdrill.parse_import_text(
            "apple #fruit,蘋果\n", fmt="csv")
        self.assertEqual(cards[0].question, "apple")
        self.assertEqual(cards[0].tags, ["fruit"])
        cards, _ = flashdrill.parse_import_text(
            "question,answer\napple #fruit,蘋果\n", fmt="csv")
        # v3.10.17: 2-col question,answer is a card itself;
        # the apple card still harvests inline tags.
        self.assertEqual(cards[0].question, "question")
        self.assertEqual(cards[1].tags, ["fruit"])
        cards, _ = flashdrill.parse_quizlet_text(
            "apple #fruit\t蘋果\n")
        self.assertEqual(cards[0].tags, ["fruit"])

    def test_tags_column_makes_question_literal(self):
        # Declared tags column (header), even with empty cells.
        cards, _ = flashdrill.parse_import_text(
            "question,answer,tags\napple #fruit,蘋果,\n",
            fmt="csv")
        self.assertEqual(cards[0].question, "apple #fruit")
        self.assertEqual(cards[0].tags, [])
        # Positional third cell (our Anki export shape).
        cards, _ = flashdrill.parse_import_text(
            "apple #fruit\t蘋果\t\n", fmt="anki")
        self.assertEqual(cards[0].question, "apple #fruit")
        # #columns directive declaring Tags.
        cards, _ = flashdrill.parse_import_text(
            "#separator:tab\n#columns:Front\tBack\tTags\n"
            "apple #fruit\t蘋果\tfood\n", fmt="txt")
        self.assertEqual(cards[0].question, "apple #fruit")
        self.assertEqual(cards[0].tags, ["food"])


class MatchParsedCardsTests(unittest.TestCase):
    def test_exact_line_then_next_unused_same_id(self):
        parsed = [Card("q", "a", line=1), Card("q", "a", line=5),
                  Card("q", "a", line=9)]
        matched = flashdrill._match_parsed_cards(
            parsed, [Card("q", "a", line=5),
                     Card("q", "a", line=0),
                     Card("q", "a", line=5)])
        self.assertEqual([c.line for c in matched], [5, 1, 9])

    def test_used_line_never_matches_again(self):
        parsed = [Card("q", "a", line=1), Card("r", "b", line=1)]
        with self.assertRaises(ValueError):
            flashdrill._match_parsed_cards(
                parsed, [Card("q", "a", line=1),
                         Card("r", "b", line=1)])

    def test_missing_card_raises(self):
        with self.assertRaises(ValueError):
            flashdrill._match_parsed_cards(
                [Card("q", "a", line=1)], [Card("x", "y", line=2)])

    def test_large_deck_matches_fast(self):
        parsed = [Card(f"q{i}", f"a{i}", line=i + 1)
                  for i in range(5000)]
        cards = list(reversed(parsed))
        started = time.monotonic()
        matched = flashdrill._match_parsed_cards(parsed, cards)
        elapsed = time.monotonic() - started
        self.assertEqual([c.line for c in matched],
                         [c.line for c in cards])
        # The old rescan was quadratic (~seconds at this size);
        # linear matching is milliseconds.  Generous bound.
        self.assertLess(elapsed, 2.0)


class AtomicWriteTests(unittest.TestCase):
    def test_preserves_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "deck.md"
            path.write_text("old", encoding="utf-8")
            os.chmod(path, 0o640)
            flashdrill._atomic_write_text(path, "new")
            self.assertEqual(path.read_text(encoding="utf-8"),
                             "new")
            if os.name != "nt":  # Windows has no POSIX mode bits
                self.assertEqual(path.stat().st_mode & 0o777,
                                 0o640)

    def test_follows_symlink_and_preserves_target_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            real = Path(folder) / "real.txt"
            real.write_text("old", encoding="utf-8")
            os.chmod(real, 0o644)
            link = Path(folder) / "link.txt"
            try:
                link.symlink_to(real)
            except OSError:
                self.skipTest("symlinks unavailable")
            flashdrill._atomic_write_text(link, "new")
            self.assertTrue(link.is_symlink())
            self.assertEqual(real.read_text(encoding="utf-8"),
                             "new")
            if os.name != "nt":  # Windows reports 0o666
                self.assertEqual(real.stat().st_mode & 0o777,
                                 0o644)

    def test_dangling_symlink_creates_target(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "created.txt"
            link = Path(folder) / "link.txt"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("symlinks unavailable")
            flashdrill._atomic_write_text(link, "hi")
            self.assertTrue(link.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"),
                             "hi")

    def test_new_file_and_missing_parent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new.txt"
            flashdrill._atomic_write_text(path, "hi")
            self.assertEqual(path.read_text(encoding="utf-8"),
                             "hi")
            with self.assertRaises(OSError):
                flashdrill._atomic_write_text(
                    Path(folder) / "nope" / "x.txt", "hi")


if __name__ == "__main__":
    unittest.main()
