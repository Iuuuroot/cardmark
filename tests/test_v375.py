"""v3.7.5 core audit fixes.

Covers: corrupt / future-version stats backed up before any
rebuild (and main only saving after a real review), linear-time
_md_inline, CLI --output refusing to overwrite its input deck,
delete-card blank collapsing scoped to the deletion junction,
cloze {{...}} restoration on edit / bulk-tag, ExamSession
rejecting foreign and post-finish answers, and sampled
multiple-choice distractors on huge pools.
"""
import contextlib
import io
import json
import random
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import flashdrill
from flashdrill import Card


def backups(directory, name="stats.json"):
    return sorted(Path(directory).glob(name + ".corrupt-*"))


class CorruptStatsTests(unittest.TestCase):
    def test_corrupt_stats_backed_up_then_rebuilt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_bytes(b"\xff\xfe{}")
            self.assertEqual(flashdrill.load_stats(path), {})
            self.assertEqual(flashdrill.load_daily(path), {})
            found = backups(tmp)
            # One backup, original bytes, despite two loads.
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0].read_bytes(), b"\xff\xfe{}")
            flashdrill.save_stats({"a": {"right": 1}}, path, daily={})
            self.assertEqual(
                flashdrill.load_stats(path)["a"]["right"], 1)
            self.assertEqual(len(backups(tmp)), 1)

    def test_future_version_stats_backed_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            original = ('{"version": 99, "cards": '
                        '{"x": {"right": 5}}, "daily": {}}')
            path.write_text(original, encoding="utf-8")
            self.assertEqual(flashdrill.load_stats(path), {})
            self.assertEqual(flashdrill.load_daily(path), {})
            found = backups(tmp)
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0].read_text(encoding="utf-8"),
                             original)

    def test_non_object_and_broken_json_backed_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            for payload in ("[1, 2, 3]", "{corrupt!!", ""):
                path.write_text(payload, encoding="utf-8")
                self.assertEqual(flashdrill.load_stats(path), {})
                self.assertTrue(any(
                    b.read_text(encoding="utf-8") == payload
                    for b in backups(tmp)), payload)

    def test_known_formats_load_without_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            # v1 question-keyed.
            path.write_text('{"What?": {"right": 3, "wrong": 1}}',
                            encoding="utf-8")
            loaded = flashdrill.load_stats(path)
            self.assertEqual(list(loaded.values())[0]["right"], 3)
            # v2 wrapped.
            path.write_text(json.dumps(
                {"version": 2, "cards": {"a": {"right": 2}}}),
                encoding="utf-8")
            self.assertEqual(flashdrill.load_stats(path)["a"]["right"],
                             2)
            # v3 wrapped + daily.
            flashdrill.save_stats(
                {"a": {"right": 4}}, path,
                daily={"2026-12-27": {"reviewed": 1, "correct": 1}})
            self.assertEqual(flashdrill.load_stats(path)["a"]["right"],
                             4)
            self.assertEqual(
                flashdrill.load_daily(path)["2026-12-27"]["reviewed"],
                1)
            self.assertEqual(backups(tmp), [])

    def test_save_over_future_file_backs_up_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            original = '{"version": 4, "cards": {"x": {"right": 9}}}'
            path.write_text(original, encoding="utf-8")
            flashdrill.save_stats({"a": {"right": 1}}, path, daily={})
            found = backups(tmp)
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0].read_text(encoding="utf-8"),
                             original)
            self.assertEqual(
                flashdrill.load_stats(path)["a"]["right"], 1)

    def test_main_saves_only_after_reviewing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck.md"
            deck.write_text("Q: q1\nA: a1\n", encoding="utf-8")
            stats = tmp / "stats.json"
            stats.write_text("{corrupt!!", encoding="utf-8")
            # Quit at the first card: file untouched, backup kept.
            with mock.patch.object(sys, "stdin", io.StringIO("q\n")), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(flashdrill.main(
                    [str(deck), "--stats-file", str(stats)]), 0)
            self.assertEqual(stats.read_text(encoding="utf-8"),
                             "{corrupt!!")
            self.assertEqual(len(backups(tmp)), 1)
            # Actually review: rebuilt as v3, backup still there.
            with mock.patch.object(sys, "stdin",
                                   io.StringIO("\n3\n")), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(flashdrill.main(
                    [str(deck), "--stats-file", str(stats)]), 0)
            self.assertEqual(
                json.loads(stats.read_text(encoding="utf-8"))
                ["version"], 3)
            self.assertEqual(
                backups(tmp)[0].read_text(encoding="utf-8"),
                "{corrupt!!")


class MdInlineLinearTests(unittest.TestCase):
    def test_bracket_flood_is_fast_and_literal(self):
        for text in ("[" * 50000, "![" * 25000,
                     "[a](x" * 10000):
            start = time.perf_counter()
            segments = flashdrill._md_inline(text, [])
            self.assertLess(time.perf_counter() - start, 2.0)
            self.assertEqual(
                "".join(s["text"] for s in segments), text)

    def test_grammar_unchanged(self):
        segments = flashdrill._md_inline(
            "**bold *it* end** and `code` [link](https://x.y) "
            "![alt](img.png) _under_ __strong__", [])
        by_text = {s["text"]: s for s in segments if s["text"]}
        self.assertIn("bold", by_text["bold "]["styles"])
        self.assertEqual(by_text["it"]["styles"],
                         ["bold", "italic"])
        self.assertIn("code", by_text["code"]["styles"])
        self.assertEqual(by_text["link"]["href"], "https://x.y")
        self.assertIn("italic", by_text["under"]["styles"])
        self.assertIn("bold", by_text["strong"]["styles"])
        images = [s for s in segments if s["kind"] == "image"]
        self.assertEqual([(s["alt"], s["src"]) for s in images],
                         [("alt", "img.png")])


class CliOutputTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.deck = self.tmp / "deck.md"
        self.deck.write_text("Q: q1\nA: a1\n", encoding="utf-8")
        self.stats = self.tmp / "stats.json"

    def tearDown(self):
        self._tmp.cleanup()

    def run_main(self, argv):
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            return flashdrill.main(argv)

    def test_export_onto_input_deck_refused(self):
        before = self.deck.read_text(encoding="utf-8")
        rc = self.run_main([str(self.deck), "--export", "csv",
                            "--output", str(self.deck),
                            "--stats-file", str(self.stats)])
        self.assertEqual(rc, 2)
        self.assertEqual(self.deck.read_text(encoding="utf-8"),
                         before)
        # A different spelling of the same path is refused too.
        rc = self.run_main(
            [str(self.deck), "--export", "csv",
             "--output", str(self.tmp / "." / "deck.md"),
             "--stats-file", str(self.stats)])
        self.assertEqual(rc, 2)
        self.assertEqual(self.deck.read_text(encoding="utf-8"),
                         before)

    def test_export_to_new_file_still_works(self):
        out = self.tmp / "out.csv"
        rc = self.run_main([str(self.deck), "--export", "csv",
                            "--output", str(out),
                            "--stats-file", str(self.stats)])
        self.assertEqual(rc, 0)
        self.assertIn("q1", out.read_text(encoding="utf-8"))

    def test_import_onto_itself_or_deck_refused(self):
        source = self.tmp / "in.csv"
        source.write_text("q,a\nq1,a1\n", encoding="utf-8")
        self.assertEqual(self.run_main(
            ["--import", str(source), "--output", str(source)]), 2)
        self.assertEqual(source.read_text(encoding="utf-8"),
                         "q,a\nq1,a1\n")
        before = self.deck.read_text(encoding="utf-8")
        self.assertEqual(self.run_main(
            [str(self.deck), "--import", str(source),
             "--output", str(self.deck)]), 2)
        self.assertEqual(self.deck.read_text(encoding="utf-8"),
                         before)
        out = self.tmp / "imported.md"
        self.assertEqual(self.run_main(
            ["--import", str(source), "--output", str(out)]), 0)
        self.assertIn("q1", out.read_text(encoding="utf-8"))

    def test_import_share_onto_itself_refused(self):
        pack = flashdrill.make_share_pack([Card("q", "a")], "pack")
        source = self.tmp / "pack.cardmark.json"
        source.write_text(json.dumps(pack), encoding="utf-8")
        before = source.read_text(encoding="utf-8")
        self.assertEqual(self.run_main(
            ["--import-share", str(source),
             "--output", str(source)]), 2)
        self.assertEqual(source.read_text(encoding="utf-8"), before)


class DeleteAndClozeTests(unittest.TestCase):
    def test_delete_preserves_other_card_code_fence_blanks(self):
        text = ("Q: keep\nA:\n```\nline1\n\n\n\nline2\n```\n\n"
                "Q: delete me\nA: gone\n\n"
                "Q: last\nA: end\n")
        cards, _ = flashdrill.parse_text(text)
        out = flashdrill.delete_card_from_text(text, cards[1])
        self.assertIn("line1\n\n\n\nline2", out)
        self.assertNotIn("delete me", out)
        self.assertEqual(
            [c.question for c in flashdrill.parse_text(out)[0]],
            ["keep", "last"])

    def test_delete_collapses_only_junction_blanks(self):
        text = ("Intro.\n\n\n\n"
                "Q: delete me\nA: gone\n\n\n\n"
                "Q: last\nA: end\n\n\nTrailing prose.\n")
        cards, _ = flashdrill.parse_text(text)
        out = flashdrill.delete_card_from_text(text, cards[0])
        # Junction collapses to one blank line; the unrelated
        # blank run before the trailing prose is untouched.
        self.assertIn("Intro.\n\nQ: last", out)
        self.assertIn("A: end\n\n\nTrailing prose.", out)

    CLOZE = ("Q: The capital of {{France}} is {{Paris}}.\n\n"
             "Q: plain\nA: p\n")

    def test_add_tags_restores_cloze(self):
        cards, _ = flashdrill.parse_text(self.CLOZE)
        self.assertTrue(cards[0].cloze)
        out = flashdrill.add_tags_in_text(
            self.CLOZE, cards[:1], ["geo"])
        self.assertIn("{{France}}", out)
        self.assertIn("{{Paris}}", out)
        parsed = flashdrill.parse_text(out)[0]
        self.assertTrue(parsed[0].cloze)
        self.assertEqual(parsed[0].question, cards[0].question)
        self.assertEqual(parsed[0].answer, cards[0].answer)
        self.assertEqual(parsed[0].tags, ["geo"])

    def test_edit_restores_cloze(self):
        cards, _ = flashdrill.parse_text(self.CLOZE)
        out = flashdrill.replace_card_in_text(
            self.CLOZE, cards[0], cards[0].question,
            cards[0].answer, "", ["geo"])
        self.assertIn("{{France}}", out)
        self.assertTrue(flashdrill.parse_text(out)[0][0].cloze)
        # Editing the answer rewrites the cloze parts to match.
        out = flashdrill.replace_card_in_text(
            self.CLOZE, cards[0], cards[0].question,
            "Spain; Madrid")
        self.assertIn("{{Spain}}", out)
        self.assertIn("{{Madrid}}", out)
        parsed = flashdrill.parse_text(out)[0][0]
        self.assertTrue(parsed.cloze)
        self.assertEqual(parsed.answer, "Spain; Madrid")

    def test_plain_card_brackets_not_clozed(self):
        text = "Q: fill [...] here\nA: word\n"
        cards, _ = flashdrill.parse_text(text)
        self.assertFalse(cards[0].cloze)
        out = flashdrill.add_tags_in_text(text, cards, ["x"])
        self.assertIn("[...]", out)
        self.assertNotIn("{{word}}", out)


class ExamSessionTests(unittest.TestCase):
    def test_foreign_and_post_finish_answers_rejected(self):
        cards = [Card("q1", "a1"), Card("q2", "a2")]
        exam = flashdrill.ExamSession(
            cards, minutes=10, clock=lambda: 0.0)
        self.assertFalse(exam.answer(Card("qx", "ax"), True))
        self.assertEqual(exam.answered, 0)
        self.assertTrue(exam.answer(cards[0], True))
        exam.finish()
        self.assertFalse(exam.answer(cards[1], True))
        self.assertEqual(exam.answered, 1)
        self.assertEqual(exam.report()["score"], 50)

    def test_empty_exam_rejects_everything(self):
        exam = flashdrill.ExamSession([], minutes=1,
                                      clock=lambda: 0.0)
        self.assertFalse(exam.answer(Card("q", "a"), True))
        self.assertEqual(exam.report()["total"], 0)


class MultipleChoicePerfTests(unittest.TestCase):
    def test_huge_pool_100_questions_fast(self):
        cards = [Card(f"question {i}", f"answer {i}",
                      tags=[f"t{i % 50}"])
                 for i in range(20000)]
        rng = random.Random(1)
        start = time.perf_counter()
        for card in cards[:100]:
            built = flashdrill.make_multiple_choice(
                card, cards, rng=rng)
            self.assertIsNotNone(built)
            self.assertEqual(len(built["options"]), 4)
            self.assertEqual(len(set(built["options"])), 4)
            self.assertEqual(
                built["options"][built["correct_index"]],
                card.answer)
        self.assertLess(time.perf_counter() - start, 1.5)

    def test_sparse_pool_still_finds_every_distractor(self):
        pool = [Card("q0", "correct")] + [
            Card(f"q{i}", "correct") for i in range(1, 5000)] + [
            Card("qa", "alpha"), Card("qb", "beta")]
        built = flashdrill.make_multiple_choice(
            pool[0], pool, rng=random.Random(3))
        self.assertEqual(sorted(built["options"]),
                         ["alpha", "beta", "correct"])
        # And a pool with no usable distractor still returns None.
        dupes = [Card("q0", "same")] + [
            Card(f"q{i}", "same") for i in range(1, 5000)]
        self.assertIsNone(flashdrill.make_multiple_choice(
            dupes[0], dupes, rng=random.Random(3)))


if __name__ == "__main__":
    unittest.main()
