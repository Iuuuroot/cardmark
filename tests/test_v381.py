"""v3.8.1 core polish.

Import-result summary API (``import_summary`` over exactly what
the parsers return, ``import_preview`` as the CSV/TSV/Anki
sibling of ``quizlet_preview``/``share_pack_preview``, and a
``summary`` key on ``quizlet_preview``), bilingual error
consistency (every user-facing error/issue the core raises or
reports now carries the v3.7.9 shape — stable English lead +
Chinese explanation — instead of English-only), and a residual
boundary scan: junk items inside a card list, junk Card/Issue
fields, and junk single-card arguments heal instead of crashing
far from the cause.
"""
import unittest

import flashdrill
from flashdrill import Card

CJK = range(0x4E00, 0x9FFF)


def assert_bilingual(case, message, english_lead):
    case.assertIn(english_lead, message)
    case.assertTrue(
        any(ord(ch) in CJK for ch in message),
        f"no Chinese explanation in {message!r}")
    case.assertIn("（", message)


class ImportSummaryTests(unittest.TestCase):
    def test_mixed_import_counts_and_copy(self):
        cards, warnings = flashdrill.parse_import_text(
            "question,answer,tags,hint\n"
            "Q1,A1,math;bio,think\n"
            "Q1,A2,,\n"
            ",empty,,\n"
            "Q2,,,\n"
            "Q3,A3,math,\n")
        summary = flashdrill.import_summary(cards, warnings)
        self.assertEqual(summary["imported"], 2)
        self.assertEqual(summary["skipped"], 3)
        self.assertEqual(summary["duplicates"], 1)
        self.assertEqual(summary["empty"], 2)
        self.assertEqual(summary["no_separator"], 0)
        self.assertEqual(summary["warning_count"], 3)
        self.assertTrue(summary["ok"])
        self.assertFalse(summary["clean"])
        self.assertFalse(summary["failed"])
        self.assertFalse(summary["truncated"])
        self.assertEqual(summary["tags"], ["bio", "math"])
        self.assertEqual(summary["tag_count"], 2)
        self.assertEqual(summary["with_hint"], 1)
        self.assertIn("Imported 2", summary["headline_en"])
        self.assertIn("3 skipped", summary["headline_en"])
        self.assertIn("已匯入 2 張卡", summary["headline_zh"])
        self.assertIn("略過 3 列", summary["headline_zh"])
        assert_bilingual(self, summary["message"], "Imported 2")
        self.assertIn("duplicate", summary["detail_en"])
        self.assertIn("重複", summary["detail_zh"])

    def test_clean_empty_and_failed_verdicts(self):
        cards, warnings = flashdrill.parse_import_text("Q1,A1\n")
        clean = flashdrill.import_summary(cards, warnings)
        self.assertTrue(clean["clean"])
        self.assertEqual(clean["detail_en"], "")
        self.assertEqual(clean["detail_zh"], "")

        empty = flashdrill.import_summary([], [])
        self.assertFalse(empty["ok"])
        self.assertIn("No cards found", empty["headline_en"])
        self.assertIn("找不到", empty["headline_zh"])

        cards, warnings = flashdrill.parse_quizlet_text(
            "a\tb", term_sep="", card_sep="newline")
        failed = flashdrill.import_summary(cards, warnings)
        self.assertTrue(failed["failed"])
        self.assertFalse(failed["ok"])
        self.assertIn("Import failed", failed["headline_en"])
        self.assertIn("匯入失敗", failed["headline_zh"])

    def test_quizlet_no_separator_and_preview_summary(self):
        preview = flashdrill.quizlet_preview(
            "a\tb\nno separator here\nc\td\n", limit=1)
        self.assertEqual(preview["total"], 2)
        self.assertEqual(len(preview["cards"]), 1)
        summary = preview["summary"]
        self.assertEqual(summary["imported"], 2)
        self.assertEqual(summary["no_separator"], 1)
        self.assertEqual(summary["skipped"], 1)
        self.assertIn("separator", summary["detail_en"])

    def test_import_preview_mirrors_quizlet_preview(self):
        preview = flashdrill.import_preview(
            "Q1,A1\nQ1,A2\nQ2,A2\n", fmt=".csv", limit=1)
        self.assertEqual(preview["total"], 2)
        self.assertEqual(len(preview["cards"]), 1)
        self.assertEqual(preview["summary"]["duplicates"], 1)
        # Junk limit heals like the other preview limits.
        self.assertEqual(
            flashdrill.import_preview("Q1,A1\n", limit="junk")
            ["total"], 1)
        self.assertEqual(
            flashdrill.import_preview(None)["summary"]["imported"],
            0)

    def test_truncated_and_suppressed_counts(self):
        summary = flashdrill.import_summary(
            [Card("Q", "A")],
            [f"import truncated at {flashdrill.IMPORT_MAX_CARDS} "
             "cards; 7 more row(s) not imported"
             "（一次最多匯入，還有 7 列未匯入，可以分批匯入）",
             "... and 23 more warning(s) suppressed"
             "（另有 23 則警告未顯示）"])
        self.assertTrue(summary["truncated"])
        self.assertEqual(summary["not_imported"], 7)
        self.assertEqual(summary["suppressed_warnings"], 23)
        self.assertIn("7 not imported", summary["headline_en"])
        self.assertIn("未匯入", summary["headline_zh"])

    def test_summary_junk_inputs_heal(self):
        summary = flashdrill.import_summary(
            [Card("Q", "A", tags=["x"], hint="h", cloze=True),
             "junk", None, 123],
            "row 2: duplicate question skipped: 'Q'"
            "（第 2 列已略過：題目重複）")
        self.assertEqual(summary["imported"], 1)
        self.assertEqual(summary["duplicates"], 1)
        self.assertEqual(summary["cloze"], 1)
        self.assertEqual(summary["with_hint"], 1)
        for junk in (None, 123, {}, object()):
            healed = flashdrill.import_summary(junk, junk)
            self.assertEqual(healed["imported"], 0)
            self.assertEqual(healed["warning_count"], 0)

    def test_duplicate_question_text_cannot_reclassify(self):
        # The skipped question itself reads like another warning
        # kind; the anchored English lead still wins.
        cards, warnings = flashdrill.parse_import_text(
            "import failed,A1\nimport failed,A2\n")
        summary = flashdrill.import_summary(cards, warnings)
        self.assertEqual(summary["duplicates"], 1)
        self.assertFalse(summary["failed"])


class BilingualErrorTests(unittest.TestCase):
    def test_value_errors_are_bilingual(self):
        cases = [
            (lambda: flashdrill.sm2_update({}, 99),
             "invalid grade"),
            (lambda: flashdrill.format_text_card("", "A"),
             "question is required"),
            (lambda: flashdrill.format_text_card("Q", ""),
             "answer is required"),
            (lambda: flashdrill.format_photo_card(
                "a.jpg", "Q", "A", placement="sideways"),
             "unknown image placement"),
            (lambda: flashdrill.export_cards([], "yaml"),
             "unknown export format"),
            (lambda: flashdrill.parse_share_pack("{}"),
             "not a CardMark share pack"),
            (lambda: flashdrill.parse_share_pack(
                {"kind": "cardmark-share", "share_version": "x",
                 "cards": []}),
             "share pack is damaged"),
            (lambda: flashdrill.parse_share_pack(
                {"kind": "cardmark-share", "share_version": 99,
                 "cards": []}),
             "newer CardMark version"),
            (lambda: flashdrill.parse_share_pack(
                {"kind": "cardmark-share", "share_version": 1,
                 "cards": "junk"}),
             "share pack cards are damaged"),
            (lambda: flashdrill.parse_share_pack(
                {"kind": "cardmark-share", "share_version": 1,
                 "cards": []}),
             "no usable cards"),
            (lambda: flashdrill.decode_share_code("hello"),
             "no CardMark share code found"),
            (lambda: flashdrill.parse_backup("{}"),
             "not a CardMark backup"),
            (lambda: flashdrill.parse_backup(
                {"kind": "cardmark-backup",
                 "backup_version": "x", "stats": {}}),
             "backup file is damaged"),
            (lambda: flashdrill.parse_backup(
                {"kind": "cardmark-backup",
                 "backup_version": 99, "stats": {}}),
             "newer CardMark version"),
            (lambda: flashdrill.parse_backup(
                {"kind": "cardmark-backup",
                 "backup_version": 1, "stats": []}),
             "backup stats are damaged"),
            (lambda: flashdrill.merge_backup(
                {}, {}, {}, mode="sideways"),
             "unknown restore mode"),
            (lambda: flashdrill.replace_card_in_text(
                "Q: a\nA: b\n", Card("nope", "x"), "q", "a"),
             "card not found in deck text"),
        ]
        for call, lead in cases:
            with self.subTest(lead=lead):
                with self.assertRaises(ValueError) as caught:
                    call()
                assert_bilingual(
                    self, str(caught.exception), lead)

    def test_deck_issues_are_bilingual(self):
        _cards, issues = flashdrill.parse_text(
            "Q: only a question\n\nQ:\nA: orphan answer\n")
        leads = [issue.message for issue in issues]
        self.assertTrue(any("missing answer" in m for m in leads))
        for message in leads:
            self.assertTrue(
                any(ord(ch) in CJK for ch in message), message)

        _cards, issues = flashdrill.parse_text(
            "Q: x\nA: y\n```\ncode\n")
        self.assertTrue(any(
            "unclosed code fence" in issue.message
            and "程式碼" in issue.message for issue in issues))

        dup = [Card("Q", "A", source="d.md", line=1),
               Card("Q", "A", source="d.md", line=3),
               Card("Q", "B", source="d.md", line=5)]
        problems = flashdrill.check_cards(dup, [])
        self.assertEqual(len(problems), 2)
        assert_bilingual(
            self, problems[0].message, "duplicate card")
        assert_bilingual(
            self, problems[1].message, "duplicate question")

        warnings = flashdrill.image_warnings(
            [Card("![x](assets/gone.jpg)", "A", source="d.md")])
        self.assertEqual(len(warnings), 1)
        assert_bilingual(
            self, warnings[0].message, "warning: image not found")

    def test_export_format_heals_like_import(self):
        card = Card("Q", "A")
        for fmt in ("csv", "CSV", ".csv", " csv "):
            self.assertIn(
                "question", flashdrill.export_cards([card], fmt))
        self.assertIn(
            "Q\tA", flashdrill.export_cards([card], ".ANKI"))


class ResidualBoundaryTests(unittest.TestCase):
    JUNK_CARDS = None  # built per-test (cards are mutable)

    def junk_cards(self):
        return [Card("Q", "A", tags=["t"], hint="h"),
                "junk", None, 123, {"question": "x"}, [1]]

    def test_junk_items_sit_out_everywhere(self):
        junk = self.junk_cards()
        self.assertEqual(
            [c.question for c in flashdrill.search_cards(junk, "")],
            ["Q"])
        self.assertEqual(
            [c.question for c in flashdrill.search_cards(junk, "Q")],
            ["Q"])
        self.assertEqual(flashdrill.dashboard_stats(junk, {})
                         ["total"], 1)
        self.assertEqual(flashdrill.deck_summaries(junk, {})
                         [0]["cards"], 1)
        self.assertEqual(flashdrill.deck_summaries(None, {}), [])
        self.assertEqual(len(flashdrill.sort_cards(junk, {})), 1)
        self.assertEqual(len(flashdrill.filter_cards(junk, {})), 1)
        self.assertEqual(len(flashdrill.learn_queue(junk, {})), 1)
        self.assertEqual(len(flashdrill.typed_queue(junk, {})), 1)
        self.assertEqual(flashdrill.match_board(junk)["pairs"], 1)
        self.assertEqual(
            len(flashdrill.build_test_paper(junk, count=5)), 1)
        self.assertEqual(
            flashdrill.test_kind_counts(junk)["truefalse"], 1)
        self.assertEqual(len(flashdrill.blocks_pool(junk)), 1)
        self.assertEqual(len(flashdrill.sprint_pool(junk)), 1)
        self.assertEqual(flashdrill.mastery_summary(junk, {})
                         ["total"], 1)
        self.assertEqual(flashdrill.starred_summary(junk, {})
                         ["total"], 1)
        self.assertEqual(flashdrill.mistake_summary(junk, {})
                         ["total"], 1)
        self.assertEqual(flashdrill.mistake_cards(junk, {}), [])
        self.assertEqual(flashdrill.starred_cards(junk, {}), [])
        self.assertEqual(flashdrill.leech_cards(junk, {}), [])
        self.assertEqual(
            flashdrill.today_recommendation(junk, {})["total"], 1)
        flashdrill.study_plan_forecast(junk, {})
        flashdrill.statistics_page_data(junk, {})
        flashdrill.achievement_badges(junk, {})
        flashdrill.stats_report(junk, {})
        self.assertEqual(len(flashdrill.smart_shuffle(junk)), 1)
        self.assertEqual(
            len(flashdrill.practice_scope_cards(junk, {})), 1)
        self.assertEqual(
            len(flashdrill.filter_by_mastery(junk, {}, None)), 1)
        self.assertEqual(flashdrill.duplicate_questions(junk), [])
        self.assertEqual(flashdrill.check_cards(junk, None), [])
        self.assertEqual(flashdrill.check_cards(junk, "junk"), [])
        self.assertEqual(flashdrill.image_warnings(junk), [])
        self.assertIn("Q,A", flashdrill.export_cards(junk, "csv"))
        self.assertIn("Q", flashdrill.printable_html(
            junk, title=None))
        self.assertEqual(flashdrill.ExamSession(junk).total, 1)
        self.assertEqual(
            flashdrill.LearnSession(junk, pool=junk).total, 1)
        self.assertEqual(flashdrill.TypedSession(junk).total, 1)
        self.assertEqual(
            flashdrill.make_share_pack(123)["card_count"], 0)
        self.assertEqual(
            flashdrill.make_backup({}, cards=junk)["stats"], {})

    def test_junk_card_fields_heal_at_construction(self):
        card = Card(None, 123, tags="solo", line="9",
                    source=None, hint=None, cloze="yes")
        self.assertEqual(card.question, "")
        self.assertEqual(card.answer, "123")
        self.assertEqual(card.tags, ["solo"])
        self.assertEqual(card.line, 9)
        self.assertEqual(card.source, "")
        self.assertEqual(card.hint, "")
        self.assertTrue(card.cloze)
        self.assertTrue(card.id)
        # Normal cards are untouched.
        normal = Card("Q", "A", tags=["t"], line=3)
        self.assertEqual(
            (normal.question, normal.answer, normal.tags,
             normal.line), ("Q", "A", ["t"], 3))
        # Post-construction mutation cannot crash id either.
        normal.question = None
        self.assertTrue(normal.id)

    def test_junk_issue_fields_heal(self):
        issues = flashdrill.check_cards(
            [Card("Q", "A")],
            [flashdrill.Issue(None, "3", None),
             flashdrill.Issue("d.md", 1, "real")])
        self.assertEqual(len(issues), 2)
        self.assertEqual(sorted(i.line for i in issues), [1, 3])

    def test_junk_single_card_arguments_heal(self):
        self.assertFalse(flashdrill.blocks_eligible(None))
        self.assertIsNone(flashdrill.dictation_plan(None))
        self.assertIsNone(
            flashdrill.make_multiple_choice(None, [Card("Q", "A")]))
        self.assertFalse(flashdrill.is_favorite({}, None))
        self.assertTrue(flashdrill.set_favorite({}, None, True))
        self.assertTrue(
            flashdrill.set_favorite(None, Card("Q", "A"), True))
        self.assertIn("想想看", flashdrill.hint_for(None))
        self.assertEqual(flashdrill.extract_images(123), [])
        self.assertEqual(
            flashdrill.split_image_segments(123),
            [("text", "123")])
        self.assertIsNone(flashdrill.resolve_image_path(None, None))
        self.assertIsNone(flashdrill.parse_grade(None))
        self.assertEqual(flashdrill.parse_grade(" good "), 3)
        healed = flashdrill.sm2_update(None, 3)
        self.assertEqual(healed["right"], 1)

    def test_junk_deck_paths_and_bulk_edit_heal(self):
        self.assertEqual(flashdrill.collect_deck_files(None),
                         ([], []))
        self.assertEqual(
            flashdrill.collect_deck_files([None, 123]), ([], []))
        self.assertEqual(flashdrill.load_decks(None), ([], []))
        self.assertEqual(flashdrill.load_decks([None]), ([], []))
        text = "Q: a\nA: b\n"
        self.assertEqual(
            flashdrill.delete_cards_from_text(text, [None, "x"]),
            text)
        self.assertEqual(
            flashdrill.add_tags_in_text(text, [None], ["t"]), text)
        with self.assertRaises(ValueError) as caught:
            flashdrill.replace_card_in_text(text, None, "q", "a")
        assert_bilingual(
            self, str(caught.exception), "card not found")

    def test_achievement_summary_junk_items(self):
        summary = flashdrill.achievement_summary(
            [None, "x", {"unlocked": True}, {"unlocked": False}])
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["unlocked"], 1)


if __name__ == "__main__":
    unittest.main()
