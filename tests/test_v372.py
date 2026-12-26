"""v3.7.2 QA regression locks for the CardMark core.

Covers: card-block spans in every deck format, quadratic
test-generation / ReDoS hot spots, corrupt stats/backup/share
healing, huge daily counts, CSV/Anki/Quizlet round-trips, deck
text escaping, multi-blank cloze grading, slash alternatives,
single-card Learn, duplicate-card Exam, study-plan/today
semantics, and a misc boundary sweep.
"""
import random
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path

import flashdrill
from flashdrill import Card

TODAY = date(2026, 12, 27)


def qa(cards):
    return [(c.question, c.answer) for c in cards]


class CardBlockSpanTests(unittest.TestCase):
    FORMATS = {
        "question": (
            "Question: q1\nAnswer: a1\n\nMiddle prose.\n\n"
            "Question: q2\nAnswer: a2\n"),
        "zh": "題目：q1\n答案：a1\n\n中間文字。\n\n題目：q2\n答案：a2\n",
        "list": "- q1\n  - a1\n\nMiddle prose.\n\n- q2\n  - a2\n",
        "list_pair": "- q1: a1\n- q2: a2\n",
        "separator": "q1\n---\na1\n---\nq2\n---\na2\n",
        "heading": "## q1\na1\n\n## q2\na2\n",
        "bold": "**Q** q1\n**A** a1\n\nProse.\n\n**Q:** q2\n**A:** a2\n",
        "plain_q": "Q: q1\nA: a1\n\nProse between.\n\nQ: q2\nA: a2\n",
        "front_answer": "q1\nAnswer: a1\n\nq2\nAnswer: a2\n",
        "heading_qa": "## Q\nq1\n## A\na1\n\n## Q\nq2\n## A\na2\n",
    }

    def test_delete_first_keeps_second_and_prose(self):
        for name, text in self.FORMATS.items():
            with self.subTest(format=name):
                cards, issues = flashdrill.parse_text(text)
                self.assertEqual(issues, [])
                self.assertEqual(qa(cards), [("q1", "a1"), ("q2", "a2")])
                out = flashdrill.delete_card_from_text(text, cards[0])
                self.assertEqual(
                    qa(flashdrill.parse_text(out)[0]), [("q2", "a2")])
                if "prose" in text.lower() or "中間" in text:
                    self.assertTrue(
                        "prose" in out.lower() or "中間" in out)

    def test_delete_second_keeps_first(self):
        for name, text in self.FORMATS.items():
            with self.subTest(format=name):
                cards, _ = flashdrill.parse_text(text)
                out = flashdrill.delete_card_from_text(text, cards[1])
                self.assertEqual(
                    qa(flashdrill.parse_text(out)[0]), [("q1", "a1")])

    def test_edit_and_add_tags_keep_neighbours(self):
        for name, text in self.FORMATS.items():
            with self.subTest(format=name):
                cards, _ = flashdrill.parse_text(text)
                out = flashdrill.replace_card_in_text(
                    text, cards[0], "newq", "newa")
                self.assertEqual(
                    qa(flashdrill.parse_text(out)[0]),
                    [("newq", "newa"), ("q2", "a2")])
                out = flashdrill.add_tags_in_text(
                    text, cards[:1], ["new"])
                parsed = flashdrill.parse_text(out)[0]
                self.assertEqual(qa(parsed),
                                 [("q1", "a1"), ("q2", "a2")])
                self.assertEqual(parsed[0].tags, ["new"])
                self.assertEqual(parsed[1].tags, [])

    def test_mixed_formats_and_multi_paragraph_answers(self):
        text = ("Question: q1\nAnswer: a1\n\nProse.\n\n"
                "- q2\n  - a2\n\n## q3\na3\n\nsecond para\n\n"
                "Q: q4\nA: a4\n")
        cards, _ = flashdrill.parse_text(text)
        self.assertEqual([c.question for c in cards],
                         ["q1", "q2", "q3", "q4"])
        out = flashdrill.delete_card_from_text(text, cards[1])
        self.assertIn("Prose.", out)
        self.assertEqual(
            [c.question for c in flashdrill.parse_text(out)[0]],
            ["q1", "q3", "q4"])
        # Heading multi-paragraph answer deletes/edits whole.
        out = flashdrill.add_tags_in_text(text, [cards[2]], ["x"])
        parsed = flashdrill.parse_text(out)[0]
        self.assertEqual(parsed[2].answer, "a3\n\nsecond para")
        self.assertEqual(parsed[2].tags, ["x"])

    def test_fenced_marker_lines_are_content(self):
        text = ("Q: q1\nA:\n```\nQ: fake\n---\n```\n\n"
                "Prose.\n\nQ: q2\nA: a2\n")
        cards, _ = flashdrill.parse_text(text)
        self.assertEqual(len(cards), 2)
        out = flashdrill.delete_card_from_text(text, cards[0])
        self.assertIn("Prose.", out)
        self.assertEqual(qa(flashdrill.parse_text(out)[0]),
                         [("q2", "a2")])


class PerformanceTests(unittest.TestCase):
    def test_test_kind_counts_2000_fast(self):
        cards = [Card(f"q{i}", f"a{i}") for i in range(2000)]
        start = time.perf_counter()
        counts = flashdrill.test_kind_counts(cards)
        self.assertLess(time.perf_counter() - start, 0.5)
        self.assertEqual(counts, {"choice": 2000, "truefalse": 2000,
                                  "matching": 2000, "written": 2000})

    def test_build_test_paper_all_same_answer_fast(self):
        cards = [Card(f"q{i}", "same") for i in range(2000)]
        start = time.perf_counter()
        paper = flashdrill.build_test_paper(
            cards, count=100, rng=random.Random(1))
        self.assertLess(time.perf_counter() - start, 0.5)
        self.assertEqual(len(paper), 100)
        self.assertTrue(all(item["kind"] in ("truefalse", "written")
                            for item in paper))
        counts = flashdrill.test_kind_counts(cards)
        self.assertEqual((counts["choice"], counts["matching"]),
                         (0, 0))

    def test_redos_inputs_fast(self):
        cases = [
            lambda: flashdrill.parse_text(
                "Q: " + "{{" * 20000 + "\nA: x\n"),
            lambda: flashdrill.strip_images("![" * 20000),
            lambda: flashdrill.speech_text("[" * 50000),
            lambda: flashdrill.normalize_question("[" * 50000),
            lambda: flashdrill.parse_import_text(
                "<" * 100000 + ",ans\n", fmt="csv"),
        ]
        for run in cases:
            start = time.perf_counter()
            run()
            self.assertLess(time.perf_counter() - start, 0.5)

    def test_cloze_image_link_normal_inputs_unchanged(self):
        cards, _ = flashdrill.parse_text(
            "Q: The capital of {{France}} is {{Paris}}.\n")
        self.assertEqual(cards[0].question,
                         "The capital of [...] is [...].")
        self.assertEqual(cards[0].answer, "France; Paris")
        self.assertEqual(
            flashdrill.extract_images(
                "a ![cat](assets/x.jpg \"t\") ![d](<my pic.png>)"),
            [("cat", "assets/x.jpg"), ("d", "my pic.png")])
        self.assertEqual(
            flashdrill.speech_text("[label](https://example.com) x"),
            "label x")


class CorruptDataTests(unittest.TestCase):
    def test_stats_file_corruption_heals(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_bytes(b"\xff\xfe{}")
            self.assertEqual(flashdrill.load_stats(path), {})
            self.assertEqual(flashdrill.load_daily(path), {})
            path.write_text(
                '{"version": 3, "cards": {"x": {"right": '
                + "9" * 5000 + "}}}", encoding="utf-8")
            loaded = flashdrill.load_stats(path)
            self.assertEqual(
                loaded["x"]["right"], flashdrill.MAX_SAFE_COUNT)
            path.write_text("[" * 100000 + "]" * 100000,
                            encoding="utf-8")
            self.assertEqual(flashdrill.load_stats(path), {})

    def test_backup_and_share_corruption_value_error(self):
        for parse in (flashdrill.parse_backup,
                      flashdrill.parse_share_pack):
            with self.assertRaises(ValueError):
                parse(b"\xff\xfe")
            with self.assertRaises(ValueError):
                parse("[" * 100000 + "]" * 100000)
        with self.assertRaises(ValueError):
            flashdrill.parse_backup(
                '{"kind": "cardmark-backup", "backup_version": '
                + "9" * 5000 + "}")
        with self.assertRaises(ValueError):
            flashdrill.parse_share_pack(
                '{"kind": "cardmark-share", "share_version": '
                + "9" * 5000 + ', "cards": []}')

    def test_deep_nesting_heals_in_backup_paths(self):
        deep = {}
        cursor = deep
        for _ in range(5000):
            cursor["x"] = {}
            cursor = cursor["x"]
        backup = flashdrill.make_backup(
            {"k": {"right": 1, "extra": deep}}, {}, {"deep": deep})
        self.assertEqual(backup["stats"]["k"]["right"], 1)
        stats, _daily, _settings = flashdrill.merge_backup(
            {}, {}, {"stats": {"k": {"right": 2, "extra": deep}},
                     "daily": {}, "settings": deep})
        self.assertEqual(stats["k"]["right"], 2)
        # Saving corrupt in-memory stats does not crash either.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            flashdrill.save_stats(
                {"k": {"right": 10 ** 400, "extra": deep}}, path,
                daily={TODAY.isoformat(): {"reviewed": 10 ** 400,
                                            "correct": 1}})
            self.assertEqual(
                flashdrill.load_stats(path)["k"]["right"],
                flashdrill.MAX_SAFE_COUNT)

    def test_huge_daily_counts_clamp(self):
        daily = {TODAY.isoformat(): {"reviewed": 10 ** 400,
                                     "correct": 10 ** 400}}
        goal = flashdrill.daily_goal_progress(daily, 20, TODAY)
        self.assertEqual(goal["today"], flashdrill.MAX_SAFE_COUNT)
        self.assertTrue(goal["reached"])
        badges = flashdrill.achievement_badges(
            [], {}, daily, today=TODAY)
        self.assertTrue(all(b["progress"] <= 1.0 for b in badges))
        page = flashdrill.statistics_page_data(
            [], {}, daily, today=TODAY)
        self.assertEqual(page["today_reviewed"],
                         flashdrill.MAX_SAFE_COUNT)
        self.assertGreater(page["goal_percent"], 100)


class ImportRoundTripTests(unittest.TestCase):
    def test_hash_initial_cards_survive(self):
        cards, _ = flashdrill.parse_import_text(
            "#tag question,ans\nq2,a2\n", fmt="csv")
        self.assertEqual(qa(cards),
                         [("#tag question", "ans"), ("q2", "a2")])
        cards, _ = flashdrill.parse_import_text(
            "#separator:tab\n#html:true\n"
            "#columns:Front\tBack\tTags\n"
            "#front\ta1\tx\nq2\ta2\ty\n", fmt="txt")
        self.assertEqual(qa(cards),
                         [("#front", "a1"), ("q2", "a2")])
        # A question that merely starts like a directive is data;
        # a lone comment line is skipped silently.
        cards, _ = flashdrill.parse_import_text(
            "#separator:tab\tans\n", fmt="txt")
        self.assertEqual(qa(cards), [("#separator:tab", "ans")])
        cards, warnings = flashdrill.parse_import_text(
            "# just a comment\nq1,a1\n", fmt="csv")
        self.assertEqual(qa(cards), [("q1", "a1")])
        self.assertEqual(warnings, [])

    def test_multiline_hash_lines_preserved(self):
        cards, _ = flashdrill.parse_import_text(
            '"line1\n#hashtag line","ans\n#answer line"\n',
            fmt="csv")
        self.assertEqual(cards[0].question, "line1\n#hashtag line")
        self.assertEqual(cards[0].answer, "ans\n#answer line")

    def test_inequality_not_eaten_as_html(self):
        cards, _ = flashdrill.parse_import_text(
            "a<b>c,ans\n", fmt="csv")
        self.assertEqual(cards[0].question, "a<b>c")
        cards, _ = flashdrill.parse_import_text(
            "Q<br>line\t<b>A</b> &amp; B\tx\n", fmt="txt")
        self.assertEqual(qa(cards), [("Q\nline", "A & B")])

    def test_empty_question_never_created(self):
        cards, warnings = flashdrill.parse_import_text(
            "#tag,ans\n,ans2\n", fmt="csv")
        self.assertEqual(qa(cards), [("#tag", "ans")])
        self.assertEqual(len(warnings), 1)
        cards, _ = flashdrill.parse_quizlet_text(
            "#tag\tans\n\tans2\n")
        self.assertEqual(qa(cards), [("#tag", "ans")])

    def test_csv_anki_export_round_trip(self):
        original = [
            Card("#tag question", "a<b>c", tags=["x"]),
            Card("line1\n#hashtag line", "ans\n#answer line"),
        ]
        for fmt in ("csv", "anki"):
            with self.subTest(fmt=fmt):
                exported = flashdrill.export_cards(original, fmt)
                back, warnings = flashdrill.parse_import_text(
                    exported, fmt=fmt)
                self.assertEqual(warnings, [])
                self.assertEqual(qa(back), qa(original))
                self.assertEqual(back[0].tags, ["x"])

    def test_deck_text_marker_lines_round_trip(self):
        card = Card(
            "q1 #tag\nQ: fake\nA: fake\nTags: x\n---\n## head\n\npara2",
            "a1\nQ: fake\nA: fake\nTags: x\n---\n## head\n\npara2",
            tags=["x"], hint="h\nHint: fake\n\npara")
        deck = flashdrill.cards_to_deck_text([card, Card("q2", "a2")])
        parsed, issues = flashdrill.parse_text(deck)
        self.assertEqual(issues, [])
        self.assertEqual(qa(parsed),
                         [(card.question, card.answer), ("q2", "a2")])
        self.assertEqual(parsed[0].tags, ["x"])
        self.assertEqual(parsed[0].hint, card.hint)


class TypedClozeTests(unittest.TestCase):
    CLOZE = Card("[...] and [...]", "France; Germany", cloze=True)

    def test_test_blocks_sprint_require_every_blank(self):
        item = {"kind": "written", "card": self.CLOZE,
                "prompt": self.CLOZE.question,
                "correct": self.CLOZE.answer, "options": [],
                "correct_index": None}
        self.assertFalse(
            flashdrill.TestSession([item]).answer("France")["correct"])
        self.assertTrue(flashdrill.TestSession([item]).answer(
            "France; Germany")["correct"])
        self.assertNotEqual(
            flashdrill.BlocksGame([self.CLOZE]).submit("France")
            ["result"], "cleared")
        self.assertEqual(
            flashdrill.BlocksGame([self.CLOZE]).submit(
                "France, Germany")["result"], "cleared")
        self.assertNotEqual(
            flashdrill.SprintGame([self.CLOZE]).submit("France")
            ["result"], "correct")
        self.assertEqual(
            flashdrill.SprintGame([self.CLOZE]).submit(
                "France; Germany")["result"], "correct")

    def test_slash_alternatives_only_when_real(self):
        for typed, expected in [
                ("1", "1/2"), ("2026", "2026/12/27"),
                ("and", "and/or"), ("or", "and/or"),
                ("h", "km/h")]:
            self.assertNotEqual(
                flashdrill.check_typed_answer(typed, expected)
                ["result"], "correct", (typed, expected))
        for typed, expected in [
                ("1/2", "1/2"), ("2026/12/27", "2026/12/27"),
                ("and/or", "and/or"), ("colour", "colour/color"),
                ("color", "colour/color"),
                ("apple", "apple / 蘋果"), ("蘋果", "apple / 蘋果"),
                ("玉山", "玉山；3952 公尺")]:
            self.assertEqual(
                flashdrill.check_typed_answer(typed, expected)
                ["result"], "correct", (typed, expected))


class SessionTests(unittest.TestCase):
    def test_learn_single_card_no_distractors(self):
        session = flashdrill.LearnSession([Card("q", "a")])
        question = session.question()
        self.assertIsNotNone(question)
        self.assertEqual(question["options"], ["a"])
        session.answer(True)
        question = session.question()
        self.assertTrue(question["reverse"])
        self.assertEqual(question["options"], ["q"])
        session.answer(True)
        self.assertTrue(session.done)

    def test_exam_duplicate_cards_complete(self):
        card = Card("q", "a")
        exam = flashdrill.ExamSession([card, card, Card("q2", "a2")])
        self.assertEqual(exam.total, 2)
        self.assertTrue(exam.answer(card, True))
        self.assertFalse(exam.done)
        self.assertTrue(exam.answer(exam.cards[1], False))
        self.assertTrue(exam.done)
        self.assertEqual(exam.report()["answered"], 2)


class PlanAndTodayTests(unittest.TestCase):
    def test_all_learned_not_yet_due_is_not_done(self):
        cards = [Card("q1", "a1"), Card("q2", "a2")]
        stats = {c.id: {"right": 5, "wrong": 0, "reps": 3,
                        "due": "2027-01-10"} for c in cards}
        info = flashdrill.study_plan_forecast(
            cards, stats, {},
            {"target_date": "2027-02-01", "daily_new": 10,
             "daily_review": 50}, today=TODAY)
        self.assertNotEqual(info["status"], "done")
        self.assertNotEqual(info["reminder"]["code"], "plan_done")
        quota_only = flashdrill.study_plan_forecast(
            cards, stats, {}, {"daily_new": 10, "daily_review": 50},
            today=TODAY)
        self.assertNotEqual(quota_only["status"], "done")
        # Due only after the target: the plan is finished.
        done = flashdrill.study_plan_forecast(
            cards, stats, {},
            {"target_date": "2027-01-05", "daily_new": 10,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(done["status"], "done")

    def test_today_plan_keeps_mistake_book(self):
        cards = [Card("q1", "a1"), Card("q2", "a2")]
        stats = {
            cards[0].id: {"right": 0, "wrong": 2, "reps": 0,
                          "due": "2027-01-10",
                          "recent_results": [0]},
            cards[1].id: {"right": 5, "wrong": 0, "reps": 3,
                          "due": "2027-01-10"},
        }
        rec = flashdrill.today_recommendation(
            cards, stats, {},
            {"target_date": "2027-02-01", "daily_new": 10,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(rec["mistakes"], 1)
        self.assertEqual(rec["total"], 1)
        self.assertEqual(rec["status"], "ready")


class MiscBoundaryTests(unittest.TestCase):
    def test_edit_distance_no_limit_symmetric_and_exact(self):
        self.assertEqual(flashdrill.edit_distance("a" * 10, "aa"), 8)
        self.assertEqual(flashdrill.edit_distance("aa", "a" * 10), 8)
        rng = random.Random(0)
        for _ in range(300):
            a = "".join(rng.choice("abc")
                        for _ in range(rng.randrange(9)))
            b = "".join(rng.choice("abc")
                        for _ in range(rng.randrange(9)))
            self.assertEqual(flashdrill.edit_distance(a, b),
                             flashdrill.edit_distance(b, a))

    def test_share_code_symmetric_and_searches_past_fake(self):
        big = flashdrill.make_share_pack(
            [Card("q" * 5000, "a" * 5000)] * 20)
        with self.assertRaises(ValueError):
            flashdrill.encode_share_code(big)
        self.assertNotIn("CM1.", flashdrill.share_text(big))
        code = flashdrill.encode_share_code(
            flashdrill.make_share_pack([Card("q", "a")]))
        parsed = flashdrill.decode_share_code(
            f"CM1.invalid!!! CM1.aaaa {code} thanks")
        self.assertEqual(parsed["card_count"], 1)
        self.assertEqual(
            flashdrill.decode_share_code(code)["card_count"], 1)

    def test_match_board_cross_ambiguity_excluded(self):
        board = flashdrill.match_board(
            [Card("same", "a1"), Card("q2", "same"),
             Card("q3", "a3")], pairs=3, rng=random.Random(1))
        texts = [tile["text"] for tile in board["tiles"]]
        self.assertEqual(len(texts), len(set(texts)))

    def test_dictation_cloze_segment_mismatch_consistent(self):
        for card in (
                Card("[...] and [...] and [...]",
                     "France; Germany", cloze=True),
                Card("[...] only", "France; Germany", cloze=True)):
            plan = flashdrill.dictation_plan(card)
            self.assertIsNotNone(plan)
            self.assertEqual(plan["speak_text"], plan["expected"])
        plan = flashdrill.dictation_plan(
            Card("[...] and [...]", "France; Germany", cloze=True))
        self.assertEqual(plan["kind"], "cloze")
        self.assertEqual(plan["speak_text"], "France and Germany")
        self.assertEqual(plan["expected"], "France; Germany")

    def test_is_due_impossible_date_heals_due(self):
        for due in ("2027-04-31", "2027-02-30", "2027-02-29",
                    "2026-13-99", "junk"):
            self.assertTrue(
                flashdrill.is_due({"due": due}, TODAY), due)
        self.assertFalse(
            flashdrill.is_due({"due": "2028-02-29"}, TODAY))
        self.assertFalse(
            flashdrill.is_due({"due": "2027-01-10"}, TODAY))

    def test_folder_string_is_one_deck_key(self):
        _folders, folder = flashdrill.create_folder([], "F", "deck1")
        self.assertEqual(folder["decks"], ["deck1"])
        folders = flashdrill.set_folder_decks(
            [{"id": "folder-1", "name": "F", "decks": []}],
            "folder-1", "deck1")
        self.assertEqual(folders[0]["decks"], ["deck1"])

    def test_clean_test_count_and_favorite_false(self):
        self.assertEqual(
            flashdrill.clean_test_count(float("inf")),
            flashdrill.TEST_DEFAULT_COUNT)
        self.assertEqual(
            flashdrill.clean_test_count(float("nan")),
            flashdrill.TEST_DEFAULT_COUNT)
        card = Card("q", "a")
        self.assertFalse(flashdrill.is_favorite(
            {card.id: {"favorite": "false"}}, card))
        self.assertTrue(flashdrill.is_favorite(
            {card.id: {"favorite": "true"}}, card))
        self.assertNotIn(
            "favorite",
            flashdrill._clean_record({"favorite": "false"}))


if __name__ == "__main__":
    unittest.main()
