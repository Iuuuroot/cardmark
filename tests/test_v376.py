"""v3.7.6 core correctness fixes.

Covers: typed answers keeping math/code symbols (-5 != 5,
C++ != c, decimals/fractions not misjudged) while English
spelling tolerance stays; SM-2 same-day repeats not inflating
the interval and junk grades raising instead of silently
becoming Good; CSV export hint column + formula-injection
escaping; merge_backup keeping the stronger record per key and
clamping daily correct <= reviewed; folder limits reporting
failure instead of silently dropping the overflow;
collect_deck_files de-duplication; friendly non-UTF-8 deck
errors.  Data formats are unchanged (additive hint column last).
"""
import contextlib
import copy
import csv
import io
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import flashdrill
from flashdrill import Card

TODAY = date(2026, 12, 27)


def blank():
    return {"right": 0, "wrong": 0, "ease": 2.5, "interval": 0,
            "reps": 0, "due": None, "last_reviewed": None}


class TypedMathSymbolTests(unittest.TestCase):
    def assertCorrect(self, typed, expected):
        result = flashdrill.check_typed_answer(typed, expected)
        self.assertEqual(result["result"], "correct",
                         (typed, expected, result))

    def assertNotCorrect(self, typed, expected):
        result = flashdrill.check_typed_answer(typed, expected)
        self.assertFalse(result["correct"], (typed, expected, result))
        self.assertNotEqual(result["result"], "correct",
                            (typed, expected, result))

    def test_sign_and_code_symbols_are_meaning(self):
        for typed, expected in [
                ("5", "-5"), ("-5", "5"), ("c", "C++"), ("c+", "C++"),
                ("c", "C#"), ("10", "10%"), ("x2", "x^2"),
                ("a b", "a+b"), ("a b", "a-b"), ("a b", "a>b"),
                ("a<b", "a>b"), ("2 3", "2*3"), ("6", "2*3"),
                ("5", "~5"), ("x", "|x|"), ("5", "5!"),
                ("90", "90°"), ("5", "$5"), ("3 30", "3:30"),
                ("temperature 5", "temperature -5"),
                ("1,2", "[1,2]")]:
            self.assertNotCorrect(typed, expected)
        # The headline cases are plain wrong, not even "near".
        self.assertEqual(flashdrill.check_typed_answer(
            "5", "-5")["result"], "wrong")
        self.assertEqual(flashdrill.check_typed_answer(
            "c", "C++")["result"], "wrong")

    def test_decimal_and_fraction_not_misjudged(self):
        for typed, expected in [
                ("314", "3.14"), ("3 14", "3.14"), ("31.4", "3.14"),
                ("12", "1/2"), ("1 2", "1/2"), ("1", "1/2"),
                ("2", "1/2"), ("2026", "2026/12/27"),
                ("h", "km/h"), ("and", "and/or")]:
            self.assertNotCorrect(typed, expected)

    def test_math_symbols_typed_exactly_or_equivalently(self):
        for typed, expected in [
                ("-5", "-5"), ("- 5", "-5"), ("－５", "-5"),
                ("C++", "C++"), ("c ++", "C++"), ("Ｃ＋＋", "C++"),
                ("C#", "C#"), ("3.14", "3.14"), (".5", "0.5"),
                ("1/2", "1/2"), ("1 / 2", "1/2"), ("½", "1/2"),
                ("x²", "x^2"), ("2^3", "2**3"), ("a + b", "a+b"),
                ("a>b", "a>b"), ("2*3", "2*3"), ("~5", "~5"),
                ("|x|", "|x|"), ("10 %", "10%"), ("5!", "5!"),
                ("[1, 2]", "[1,2]"), ("H2O", "H₂O"),
                ("Ｈ２Ｏ", "H2O"), ("km/h", "km/h")]:
            self.assertCorrect(typed, expected)

    def test_english_tolerance_kept(self):
        for typed, expected in [
                ("paris", "Paris."), ("NEW   york", "New York"),
                ("dont", "don't"), ("well known", "well-known"),
                ("covid 19", "covid-19"), ("e mail", "e-mail"),
                ("3952", "3,952"), ("玉山", "玉山（3,952 公尺）"),
                ("colour", "colour/color"),
                ("color", "colour/color"),
                ("apple", "apple / 蘋果"), ("bold", "**bold**"),
                ("the apple is red", "the **apple** is red"),
                ("git init", "`git init`"), ("heading", "# heading"),
                ("quote", "> quote"), ("end 5", "end. 5")]:
            self.assertCorrect(typed, expected)
        # Spelling slips are still "near", never correct.
        for typed, expected in [("appel", "apple"),
                                ("aple", "apple"),
                                ("cafe", "café"),
                                ("bananna", "banana")]:
            result = flashdrill.check_typed_answer(typed, expected)
            self.assertEqual(result["result"], "near",
                             (typed, expected, result))

    def test_normalize_typed_exact_forms(self):
        norm = flashdrill.normalize_typed_answer
        self.assertEqual(norm("-5"), "-5")
        self.assertEqual(norm("C++"), "c++")
        self.assertEqual(norm("3.14"), "3.14")
        self.assertEqual(norm("1/2"), "1/2")
        self.assertEqual(norm("well-known"), "well known")
        self.assertEqual(norm("don't"), "dont")

    def test_cloze_and_spell_and_eligibility_keep_symbols(self):
        result = flashdrill.check_typed_for_card(
            "-5; 3.14", "-5; 3.14", cloze=True)
        self.assertTrue(result["correct"], result)
        result = flashdrill.check_typed_for_card(
            "5; 3.14", "-5; 3.14", cloze=True)
        self.assertFalse(result["correct"], result)
        self.assertEqual(
            flashdrill.spell_hint("C#")["masked"], "_#")
        # Question/answer differing only by a sign are a fair
        # typed card, not "question == answer".
        self.assertTrue(flashdrill._typed_eligible(
            Card("-5", "5"), "write"))


class SM2SameDayTests(unittest.TestCase):
    def test_same_day_good_spam_does_not_inflate(self):
        rec = blank()
        for _ in range(5):
            flashdrill.sm2_update(rec, 3, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))
        self.assertEqual(rec["due"],
                         (TODAY + timedelta(days=1)).isoformat())
        self.assertEqual(rec["ease"], 2.5)
        # Practice still counts.
        self.assertEqual(rec["right"], 5)
        self.assertEqual(rec["recent_results"], [1] * 5)

    def test_progression_across_days_then_same_day_freeze(self):
        rec = blank()
        flashdrill.sm2_update(rec, 3, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))
        flashdrill.sm2_update(rec, 3, TODAY + timedelta(days=1))
        self.assertEqual((rec["reps"], rec["interval"]), (2, 6))
        # Repeating later that same day changes nothing.
        flashdrill.sm2_update(rec, 3, TODAY + timedelta(days=1))
        flashdrill.sm2_update(rec, 4, TODAY + timedelta(days=1))
        self.assertEqual((rec["reps"], rec["interval"]), (2, 6))
        self.assertEqual(rec["due"],
                         (TODAY + timedelta(days=7)).isoformat())
        # The next real review day progresses normally.
        flashdrill.sm2_update(rec, 3, TODAY + timedelta(days=7))
        self.assertEqual(rec["reps"], 3)
        self.assertEqual(rec["interval"], round(6 * rec["ease"]))

    def test_same_day_easy_does_not_farm_ease(self):
        rec = blank()
        flashdrill.sm2_update(rec, 4, TODAY)
        ease = rec["ease"]
        self.assertGreater(ease, 2.5)
        for _ in range(4):
            flashdrill.sm2_update(rec, 4, TODAY)
        self.assertEqual(rec["ease"], ease)
        self.assertEqual(rec["interval"], 1)

    def test_same_day_again_resets_once(self):
        rec = {"right": 5, "wrong": 0, "ease": 2.5, "interval": 15,
               "reps": 3, "due": TODAY.isoformat(),
               "last_reviewed": (TODAY - timedelta(days=15)).isoformat()}
        flashdrill.sm2_update(rec, 3, TODAY)
        self.assertGreater(rec["interval"], 15)
        flashdrill.sm2_update(rec, 1, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (0, 1))
        self.assertEqual(rec["due"],
                         (TODAY + timedelta(days=1)).isoformat())
        ease = rec["ease"]
        self.assertLess(ease, 2.5)
        # Repeated Again presses do not keep tanking ease.
        flashdrill.sm2_update(rec, 1, TODAY)
        flashdrill.sm2_update(rec, 1, TODAY)
        self.assertEqual(rec["ease"], ease)
        self.assertEqual(rec["wrong"], 3)
        # Relearning the same day takes the first step only.
        flashdrill.sm2_update(rec, 3, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))
        flashdrill.sm2_update(rec, 3, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))

    def test_same_day_hard_freezes(self):
        rec = blank()
        flashdrill.sm2_update(rec, 3, TODAY)
        flashdrill.sm2_update(rec, 2, TODAY)
        self.assertEqual((rec["reps"], rec["interval"]), (1, 1))
        self.assertEqual(rec["right"], 2)

    def test_legacy_mistake_book_still_graduates_same_day(self):
        rec = {"right": 1, "wrong": 3, "reps": 0}
        flashdrill.sm2_update(rec, 3, today=TODAY)
        self.assertTrue(flashdrill.in_mistake_book(rec))
        flashdrill.sm2_update(rec, 3, today=TODAY)
        self.assertFalse(flashdrill.in_mistake_book(rec))
        self.assertEqual(rec["interval"], 1)

    def test_junk_grade_raises_and_touches_nothing(self):
        for junk in (99, 0, 5, -1, "junk", "3", None, True, 3.5,
                     float("nan")):
            rec = blank()
            before = copy.deepcopy(rec)
            with self.assertRaises(ValueError, msg=repr(junk)):
                flashdrill.sm2_update(rec, junk, TODAY)
            self.assertEqual(rec, before, repr(junk))
            daily = {}
            with self.assertRaises(ValueError, msg=repr(junk)):
                flashdrill.record_review_day(daily, junk, TODAY)
            self.assertEqual(daily, {}, repr(junk))
        # Real grades still work everywhere.
        for grade in (1, 2, 3, 4):
            rec = blank()
            flashdrill.sm2_update(rec, grade, TODAY)
            self.assertEqual(rec["right"] + rec["wrong"], 1)


class CsvExportTests(unittest.TestCase):
    def test_hint_column_last_and_round_trip(self):
        cards = [Card("q1", "a1", ["x"], "deck.md", hint="think"),
                 Card("q2", "a2")]
        out = flashdrill.export_cards(cards, "csv")
        # v3.10.17: export carries a UTF-8 BOM for Excel
        rows = list(csv.reader(io.StringIO(out.lstrip("\ufeff"))))
        self.assertEqual(rows[0], ["question", "answer", "tags",
                                   "source", "hint"])
        self.assertEqual(rows[1],
                         ["q1", "a1", "x", "deck.md", "think"])
        self.assertEqual(rows[2][4], "")
        back, warnings = flashdrill.parse_import_text(out, fmt="csv")
        self.assertEqual(warnings, [])
        self.assertEqual([(c.question, c.answer, c.hint)
                          for c in back],
                         [("q1", "a1", "think"), ("q2", "a2", "")])
        self.assertEqual(back[0].tags, ["x"])

    def test_formula_injection_escaped_every_cell(self):
        cards = [Card("=SUM(A1:A2)", "+2+3", ["=evil"], "-2+3",
                      hint="@SUM(1)"),
                 Card("  =cmd", "-x", [], "deck.md", hint="=1+1"),
                 Card("'=SUM", "quoted")]
        out = flashdrill.export_cards(cards, "csv")
        rows = list(csv.reader(io.StringIO(out)))
        for row in rows[1:]:
            for cell in row:
                self.assertFalse(
                    flashdrill._is_formula_cell(cell),
                    (row, cell))
        self.assertEqual(rows[1][0], "'=SUM(A1:A2)")
        self.assertEqual(rows[1][1], "'+2+3")
        self.assertEqual(rows[1][4], "'@SUM(1)")
        self.assertEqual(rows[2][0], "'  =cmd")
        # Our own import strips the escape back off exactly.
        back, warnings = flashdrill.parse_import_text(out, fmt="csv")
        self.assertEqual(warnings, [])
        self.assertEqual(back[0].question, "=SUM(A1:A2)")
        self.assertEqual(back[0].answer, "+2+3")
        self.assertEqual(back[0].hint, "@SUM(1)")
        self.assertEqual(back[1].question, "=cmd")
        self.assertEqual(back[1].answer, "-x")
        # A genuine leading apostrophe survives the round-trip.
        self.assertEqual(rows[3][0], "''=SUM")
        self.assertEqual(back[2].question, "'=SUM")

    def test_plain_signed_numbers_not_escaped(self):
        cards = [Card("temp?", "-5", hint="+3.14"),
                 Card("pct?", "-10%")]
        rows = list(csv.reader(io.StringIO(
            flashdrill.export_cards(cards, "csv"))))
        self.assertEqual(rows[1][1], "-5")
        self.assertEqual(rows[1][4], "+3.14")
        self.assertEqual(rows[2][1], "-10%")

    def test_old_csv_without_hint_still_imports(self):
        back, warnings = flashdrill.parse_import_text(
            "question,answer,tags,source\nq,a,x,deck.md\n",
            fmt="csv")
        self.assertEqual(warnings, [])
        self.assertEqual([(c.question, c.answer, c.hint)
                          for c in back], [("q", "a", "")])


class MergeBackupTests(unittest.TestCase):
    def test_incoming_duplicate_key_keeps_stronger_both_orders(self):
        strong = {"question": "q", "answer": "a", "right": 9,
                  "wrong": 1, "interval": 30, "reps": 4,
                  "last_reviewed": "2026-12-20"}
        weak = {"question": "q", "answer": "a", "right": 1,
                "wrong": 0, "interval": 1, "reps": 1,
                "last_reviewed": "2026-12-26", "favorite": True}
        for stats_in in ({"k1": strong, "k2": weak},
                         {"k1": weak, "k2": strong}):
            stats, _daily, _ = flashdrill.merge_backup(
                {}, {}, {"stats": copy.deepcopy(stats_in)})
            self.assertEqual(len(stats), 1)
            rec = next(iter(stats.values()))
            self.assertEqual(rec["right"], 9)
            self.assertEqual(rec["interval"], 30)
            # The weaker duplicate's star survives.
            self.assertTrue(rec["favorite"])

    def test_tie_keeps_more_progressed_schedule(self):
        base = {"question": "q", "answer": "a", "right": 3,
                "wrong": 1, "last_reviewed": "2026-12-20"}
        stats, _d, _ = flashdrill.merge_backup({}, {}, {"stats": {
            "k1": dict(base, interval=30, reps=4),
            "k2": dict(base, interval=1, reps=1)}})
        rec = next(iter(stats.values()))
        self.assertEqual(rec["interval"], 30)

    def test_merge_against_current_keeps_stronger(self):
        card = Card("q", "a")
        current = {card.id: {"right": 10, "wrong": 0,
                             "interval": 60,
                             "last_reviewed": "2026-12-01"}}
        backup = {"stats": {"x": {
            "question": "q", "answer": "a", "right": 1,
            "wrong": 0, "interval": 1,
            "last_reviewed": "2026-12-26", "favorite": True}}}
        stats, _d, _ = flashdrill.merge_backup(current, {}, backup)
        self.assertEqual(stats[card.id]["right"], 10)
        self.assertTrue(stats[card.id]["favorite"])

    def test_daily_correct_clamped_to_reviewed(self):
        backup = {"stats": {}, "daily": {
            "2026-12-27": {"reviewed": 2, "correct": 99},
            "2026-12-26": {"reviewed": 5, "correct": 5}}}
        _s, daily, _ = flashdrill.merge_backup(
            {}, {"2026-12-27": {"reviewed": 10, "correct": 0},
                 "2026-12-25": {"reviewed": 1, "correct": 7}},
            copy.deepcopy(backup))
        for entry in daily.values():
            self.assertLessEqual(entry["correct"],
                                 entry["reviewed"], daily)
        # v3.10.463: correct 99 clamps to its own reviewed
        # 2 before merging, not evidence of 10/10.
        self.assertEqual(daily["2026-12-27"],
                         {"reviewed": 10, "correct": 2})
        self.assertEqual(daily["2026-12-25"],
                         {"reviewed": 1, "correct": 1})
        # Overwrite mode clamps too.
        _s, daily, _ = flashdrill.merge_backup(
            {}, {}, copy.deepcopy(backup), mode="overwrite")
        self.assertEqual(daily["2026-12-27"],
                         {"reviewed": 2, "correct": 2})

    def test_clean_stats_key_collision_keeps_stronger(self):
        cleaned = flashdrill._clean_stats({
            1: {"right": 9, "wrong": 0, "interval": 30},
            "1": {"right": 1, "wrong": 0, "interval": 1,
                  "favorite": True}})
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned["1"]["right"], 9)
        self.assertTrue(cleaned["1"]["favorite"])


class FolderLimitTests(unittest.TestCase):
    def test_create_at_folder_limit_reports_failure(self):
        folders = [{"id": f"f{i}", "name": f"F{i}", "decks": []}
                   for i in range(flashdrill.MAX_FOLDERS)]
        result, folder = flashdrill.create_folder(folders, "新資料夾")
        self.assertIsNone(folder)
        self.assertEqual(len(result), flashdrill.MAX_FOLDERS)
        self.assertEqual([f["name"] for f in result],
                         [f"F{i}" for i in range(
                             flashdrill.MAX_FOLDERS)])
        # One below the limit still creates, then the next fails.
        result, folder = flashdrill.create_folder(
            folders[:-1], "最後一個")
        self.assertIsNotNone(folder)
        self.assertEqual(len(result), flashdrill.MAX_FOLDERS)
        result2, folder2 = flashdrill.create_folder(result, "爆了")
        self.assertIsNone(folder2)
        self.assertEqual(len(result2), flashdrill.MAX_FOLDERS)

    def test_create_with_too_many_decks_reports_failure(self):
        decks = [f"d{i}.md" for i in range(
            flashdrill.MAX_FOLDER_DECKS + 1)]
        result, folder = flashdrill.create_folder([], "f", decks)
        self.assertIsNone(folder)
        self.assertEqual(result, [])
        result, folder = flashdrill.create_folder(
            [], "f", decks[:-1])
        self.assertIsNotNone(folder)
        self.assertEqual(len(folder["decks"]),
                         flashdrill.MAX_FOLDER_DECKS)

    def test_toggle_at_deck_limit_reports_failure(self):
        decks = [f"d{i}.md" for i in range(
            flashdrill.MAX_FOLDER_DECKS)]
        folders, folder = flashdrill.create_folder([], "f", decks)
        result, member = flashdrill.toggle_deck_in_folder(
            folders, folder["id"], "one-more.md")
        self.assertFalse(member)
        kept = flashdrill.find_folder(result, folder["id"])
        self.assertEqual(kept["decks"], decks)
        # Removal always works, then adding works again.
        result, member = flashdrill.toggle_deck_in_folder(
            result, folder["id"], decks[0])
        self.assertFalse(member)
        self.assertEqual(len(flashdrill.find_folder(
            result, folder["id"])["decks"]),
            flashdrill.MAX_FOLDER_DECKS - 1)
        result, member = flashdrill.toggle_deck_in_folder(
            result, folder["id"], "one-more.md")
        self.assertTrue(member)
        # Unknown folder / empty key: failure, unchanged.
        result, member = flashdrill.toggle_deck_in_folder(
            result, "nope", "x.md")
        self.assertFalse(member)


class CollectAndLoadDeckTests(unittest.TestCase):
    def test_collect_deck_files_dedupes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sub").mkdir()
            a = root / "a.md"
            b = root / "sub" / "b.md"
            a.write_text("Q: a\nA: 1\n", encoding="utf-8")
            b.write_text("Q: b\nA: 2\n", encoding="utf-8")
            missing = root / "gone.md"
            files, missing_list = flashdrill.collect_deck_files([
                a, root, root / "sub", Path(tmp) / "." / "a.md",
                a, missing, missing])
            self.assertEqual([f.resolve() for f in files],
                             [a.resolve(), b.resolve()])
            self.assertEqual(missing_list, [missing])
            # Loading the collected files yields each card once.
            cards, issues = flashdrill.load_decks(files)
            self.assertEqual(issues, [])
            self.assertEqual(len(cards), 2)

    def test_collect_deck_files_symlink_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / "a.md"
            a.write_text("Q: a\nA: 1\n", encoding="utf-8")
            link = root / "link.md"
            try:
                os.symlink(a, link)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            files, _missing = flashdrill.collect_deck_files(
                [a, link])
            self.assertEqual(len(files), 1)

    def test_non_utf8_deck_friendly_issue_others_still_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.md"
            good.write_text("Q: ok\nA: yes\n", encoding="utf-8")
            bad = root / "big5.md"
            bad.write_bytes("Q: 問題\nA: 答案\n".encode("big5"))
            cards, issues = flashdrill.load_decks([bad, good])
            self.assertEqual([(c.question, c.answer)
                              for c in cards], [("ok", "yes")])
            self.assertEqual(len(issues), 1)
            self.assertIn("UTF-8", issues[0].message)
            self.assertIn("big5.md", issues[0].message)
            # parse_deck raises a clear ValueError, not a codec
            # traceback type.
            with self.assertRaises(ValueError) as caught:
                flashdrill.parse_deck(bad)
            self.assertNotIsInstance(caught.exception,
                                     UnicodeDecodeError)
            self.assertIn("UTF-8", str(caught.exception))
            # CLI --check reports it and fails cleanly.
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = flashdrill.main([str(bad), "--check"])
            self.assertEqual(code, 1)
            self.assertIn("UTF-8", out.getvalue())

    def test_missing_deck_file_is_issue_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            cards, issues = flashdrill.load_decks(
                [Path(tmp) / "gone.md"])
            self.assertEqual(cards, [])
            self.assertEqual(len(issues), 1)
            self.assertIn("gone.md", issues[0].message)


if __name__ == "__main__":
    unittest.main()
