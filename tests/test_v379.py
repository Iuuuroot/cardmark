"""v3.7.9 core experience.

Covers: search_cards speed on a large deck (de-duplicated
longest-first tokens, list-compare cache key) and filter
consistency (hint searched like mobile, None/junk tolerance
shared by search_cards / filter_cards / filter_by_mastery,
tag normalization on both sides); bilingual, actionable
import warnings; one CLI error/warning shape with defined
exit codes and no tracebacks for unreadable/unwritable
files; and the residual audit items — a true/false with no
distinct answer is a last resort and never always-True, and
make_multiple_choice options<=1 is defined as None.
"""
import contextlib
import io
import random
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill
from flashdrill import Card


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(err):
        code = flashdrill.main(argv)
    return code, out.getvalue(), err.getvalue()


class SearchFilterConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.deck = [
            Card("Capital of France?", "Paris", ["Geo"],
                 hint="Eiffel Tower"),
            Card("2 + 2", "4", ["Math"]),
            Card("Water formula?", "H2O", ["science"]),
        ]

    def test_hint_is_searched_like_mobile(self):
        self.assertEqual(
            [c.answer for c in
             flashdrill.search_cards(self.deck, "eiffel")],
            ["Paris"])

    def test_none_and_junk_heal_the_same_everywhere(self):
        self.assertEqual(flashdrill.search_cards(None, "paris"), [])
        self.assertEqual(len(flashdrill.search_cards(
            self.deck, None)), 3)
        self.assertEqual(len(flashdrill.search_cards(
            self.deck, ["junk"])), 3)
        self.assertEqual(flashdrill.filter_cards(None, None), [])
        self.assertEqual(
            flashdrill.filter_by_mastery(None, None, "unseen"), [])
        self.assertEqual(len(flashdrill.filter_cards(
            self.deck, None, mastery="bogus")), 3)
        self.assertEqual(len(flashdrill.filter_by_mastery(
            self.deck, None, "bogus")), 3)

    def test_tag_normalization_agrees(self):
        for wanted in (["math"], ["MATH"], ["#Math "], "Math"):
            self.assertEqual(
                [c.answer for c in flashdrill.filter_cards(
                    self.deck, {}, tags=wanted)], ["4"], wanted)
        self.assertEqual(
            [c.answer for c in
             flashdrill.search_cards(self.deck, "#MATH")], ["4"])
        # Search + filter compose to the same card.
        found = flashdrill.search_cards(self.deck, "capital")
        self.assertEqual(
            [c.answer for c in flashdrill.filter_cards(
                found, {}, tags=["geo"])], ["Paris"])

    def test_cache_invalidates_on_hint_and_tag_mutation(self):
        card = self.deck[0]
        self.assertEqual(len(flashdrill.search_cards(
            self.deck, "eiffel")), 1)
        card.hint = "Seine river"
        self.assertEqual(flashdrill.search_cards(
            self.deck, "eiffel"), [])
        self.assertEqual(len(flashdrill.search_cards(
            self.deck, "seine")), 1)
        card.tags.append("Europe")
        self.assertEqual(len(flashdrill.search_cards(
            self.deck, "#europe")), 1)
        card.tags.remove("Europe")
        self.assertEqual(flashdrill.search_cards(
            self.deck, "#europe"), [])

    def test_duplicate_and_reordered_tokens(self):
        self.assertEqual(len(flashdrill.search_cards(
            self.deck, "paris paris PARIS")), 1)
        self.assertEqual(flashdrill.search_cards(
            self.deck, "paris zzznotfound"), [])

    def test_large_deck_search_fast_and_correct(self):
        deck = [Card(f"question {i} biology mitochondria",
                     f"answer {i} photosynthesis",
                     tags=[f"t{i % 20}", "Math"], hint=f"hint {i}")
                for i in range(20000)]
        self.assertEqual(len(flashdrill.search_cards(
            deck, "mitochondria")), 20000)   # cold: builds caches
        start = time.perf_counter()
        for query in ("mitochondria", "zzzznotfound",
                      "biology photosynthesis", "#math",
                      "question zzzznotfound"):
            flashdrill.search_cards(deck, query)
        # Warm locally ~35 ms for all five (was ~85 ms);
        # generous ceiling for slow CI.
        self.assertLess(time.perf_counter() - start, 1.0)
        self.assertEqual(len(flashdrill.filter_cards(
            deck, {}, tags=["math"])), 20000)
        self.assertEqual(flashdrill.filter_cards(
            deck, {}, tags=["nope"]), [])


class ImportWarningTests(unittest.TestCase):
    def assert_bilingual(self, warning, *english):
        for text in english:
            self.assertIn(text, warning)
        self.assertTrue(any("\u4e00" <= ch <= "\u9fff"
                            for ch in warning), warning)

    def test_csv_warnings_bilingual(self):
        cards, warnings = flashdrill.parse_import_text(
            "q1,a1\nq1,a2\n,orphan\nq2,\n")
        self.assertEqual(len(cards), 1)
        self.assertEqual(len(warnings), 3)
        self.assert_bilingual(warnings[0], "row 2", "duplicate")
        self.assert_bilingual(warnings[1], "row 3", "empty question")
        self.assert_bilingual(warnings[2], "row 4", "empty answer")

    def test_quizlet_warnings_bilingual(self):
        cards, warnings = flashdrill.parse_quizlet_text(
            "apple\t蘋果\nno separator here\napple\tx")
        self.assertEqual(len(cards), 1)
        self.assert_bilingual(warnings[0], "card 2", "separator")
        self.assert_bilingual(warnings[1], "card 3", "duplicate")
        _cards, warnings = flashdrill.parse_quizlet_text(
            ",orphan", term_sep="comma")
        self.assert_bilingual(warnings[0], "card 1", "empty term")
        _cards, warnings = flashdrill.parse_quizlet_text(
            "a\tb", term_sep="", card_sep="")
        self.assert_bilingual(warnings[0], "empty")
        _cards, warnings = flashdrill.parse_quizlet_text(
            "a\tb", term_sep="tab", card_sep="tab")
        self.assert_bilingual(warnings[0], "differ")

    def test_truncation_and_cap_warnings_bilingual(self):
        text = "\n".join(f"q{i},a{i}" for i in range(10))
        old = flashdrill.IMPORT_MAX_CARDS
        flashdrill.IMPORT_MAX_CARDS = 5
        try:
            cards, warnings = flashdrill.parse_import_text(text)
        finally:
            flashdrill.IMPORT_MAX_CARDS = old
        self.assertEqual(len(cards), 5)
        self.assert_bilingual(warnings[0], "truncated",
                              "5 more row(s)")
        capped = flashdrill._cap_import_warnings(
            [f"w{i}" for i in range(150)])
        self.assertEqual(len(capped), 101)
        self.assert_bilingual(capped[-1], "50 more warning(s)")


class CliMessageTests(unittest.TestCase):
    def test_no_decks_and_missing_file(self):
        code, _out, err = run_main([])
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("Error: "), err)
        self.assertIn("請至少提供", err)
        code, _out, err = run_main(["no-such-deck-379.md"])
        self.assertEqual(code, 2)
        self.assertIn("Error: file not found", err)
        self.assertIn("找不到檔案", err)

    def test_no_cards_is_error_code_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "empty.md"
            deck.write_text("# Just a title\n", encoding="utf-8")
            code, _out, err = run_main(
                [str(deck), "--stats-file",
                 str(Path(tmp) / "stats.json")])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("Error: no cards found"), err)
        self.assertIn("找不到任何卡片", err)

    def test_import_warnings_on_stderr_bilingual(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            src.write_text("q1,a1\nq1,a2\n", encoding="utf-8")
            code, out, err = run_main(["--import", str(src)])
        self.assertEqual(code, 0)
        self.assertIn("q1", out)               # stdout stays clean
        self.assertIn("Warning: row 2: duplicate", err)
        self.assertIn("題目重複", err)

    def test_unreadable_import_is_error_not_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "bad.csv"
            src.write_bytes(b"q,a\n\xff\xfe\xfd,x\n")
            code, _out, err = run_main(["--import", str(src)])
        self.assertEqual(code, 2)
        self.assertIn("Error: cannot read", err)
        self.assertIn("無法讀取", err)

    def test_unwritable_output_is_error_not_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            src.write_text("q1,a1\n", encoding="utf-8")
            code, _out, err = run_main(
                ["--import", str(src), "--output",
                 str(Path(tmp) / "no-dir" / "out.md")])
        self.assertEqual(code, 2)
        self.assertIn("Error: cannot write", err)
        self.assertIn("無法寫入", err)

    def test_check_image_warning_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.md"
            deck.write_text(
                "Q: ![cat](missing.png) What animal?\nA: cat\n",
                encoding="utf-8")
            code, out, _err = run_main(
                [str(deck), "--check", "--stats-file",
                 str(Path(tmp) / "stats.json")])
        self.assertEqual(code, 0)   # image warnings never fail
        self.assertIn("Warning: ", out)
        self.assertIn("image not found", out)
        self.assertIn("找不到這張圖片", out)
        self.assertNotIn("warning: image", out)


class TrueFalseResidualTests(unittest.TestCase):
    def test_one_card_defaults_to_written_not_always_true(self):
        one = [Card("Capital of France?", "Paris")]
        for seed in range(10):
            paper = flashdrill.build_test_paper(
                one, rng=random.Random(seed))
            self.assertEqual(len(paper), 1)
            self.assertEqual(paper[0]["kind"], "written")
        # Counts still advertise true/false as servable.
        self.assertEqual(flashdrill.test_kind_counts(one)[
            "truefalse"], 1)

    def test_forced_truefalse_single_card_is_a_coin_flip(self):
        one = [Card("Capital of France?", "Paris")]
        items = [flashdrill.build_test_paper(
            one, kinds=["truefalse"], rng=random.Random(seed))[0]
            for seed in range(40)]
        self.assertTrue(any(i["is_true"] for i in items))
        self.assertTrue(any(not i["is_true"] for i in items))
        for item in items:
            if item["is_true"]:
                self.assertEqual(item["statement"], "Paris")
                self.assertEqual(item["correct_index"], 0)
            else:
                self.assertNotEqual(
                    flashdrill.normalize_answer(item["statement"]),
                    flashdrill.normalize_answer("Paris"))
                self.assertEqual(item["correct_index"], 1)

    def test_numeric_false_statement_bumps_number(self):
        one = [Card("Year WWII ended?", "1945")]
        statements = {flashdrill.build_test_paper(
            one, kinds=["truefalse"], rng=random.Random(seed)
        )[0]["statement"] for seed in range(40)}
        self.assertEqual(statements, {"1945", "1946"})

    def test_all_same_answer_prefers_written(self):
        deck = [Card(f"q{i}", "same") for i in range(5)]
        paper = flashdrill.build_test_paper(
            deck, count=5, rng=random.Random(1))
        self.assertTrue(all(i["kind"] == "written" for i in paper))

    def test_normal_truefalse_unchanged(self):
        deck = [Card(f"q{i}", f"a{i}") for i in range(6)]
        paper = flashdrill.build_test_paper(
            deck, count=6, kinds=["truefalse"],
            rng=random.Random(13))
        for item in paper:
            self.assertIn(item["statement"],
                          [c.answer for c in deck])
            self.assertEqual(item["is_true"],
                             item["statement"] == item["correct"])


class MultipleChoiceOptionsTests(unittest.TestCase):
    def setUp(self):
        self.deck = [Card(f"q{i}", f"a{i}") for i in range(20)]

    def test_options_at_most_one_is_none(self):
        for options in (1, 0, -3):
            self.assertIsNone(flashdrill.make_multiple_choice(
                self.deck[0], self.deck, options=options,
                rng=random.Random(1)), options)

    def test_options_junk_heals_and_caps(self):
        for options, expected in (("junk", 4), (None, 4),
                                  (True, 4), (2.9, 2), (999, 10)):
            built = flashdrill.make_multiple_choice(
                self.deck[0], self.deck, options=options,
                rng=random.Random(1))
            self.assertEqual(len(built["options"]), expected,
                             options)
            self.assertEqual(
                built["options"][built["correct_index"]], "a0")


if __name__ == "__main__":
    unittest.main()
