"""v3.5.6: Write + Spell typed modes, BOM import fix (desktop+mobile)."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import flashdrill
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)
BOM = "\ufeff"


def deck():
    return [Card("蘋果", "apple"), Card("香蕉", "banana"),
            Card("法國首都", "Paris")]


class BomTests(unittest.TestCase):
    def test_bom_qa_first_card(self):
        cards, issues = flashdrill.parse_text(
            BOM + "Q: hi\nA: yo\n\nQ: bye\nA: see\n")
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("hi", "yo"), ("bye", "see")])
        self.assertEqual(issues, [])

    def test_bom_heading_first_card_not_zero(self):
        cards, _ = flashdrill.parse_text(
            BOM + "## 台灣最高的山？\n玉山\n\n## 水的化學式？\nH2O\n")
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("台灣最高的山？", "玉山"),
                          ("水的化學式？", "H2O")])

    def test_bom_title_bold_and_list(self):
        cards, _ = flashdrill.parse_text(
            BOM + "# My Deck\n\n**Q** Capital?\n**A** Paris\n")
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("Capital?", "Paris")])
        cards, _ = flashdrill.parse_text(BOM + "- 蘋果：apple\n")
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("蘋果", "apple")])

    def test_bom_csv_header_and_first_row(self):
        cards, warnings = flashdrill.parse_import_text(
            BOM + "question,answer,tags\nhi,yo,\n", "csv")
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("hi", "yo")])
        self.assertEqual(warnings, [])
        cards, _ = flashdrill.parse_import_text(
            BOM + "hi,yo\nbye,see\n", "csv")
        self.assertEqual([c.question for c in cards], ["hi", "bye"])

    def test_bom_anki_separator_and_quoted_field(self):
        cards, warnings = flashdrill.parse_import_text(
            BOM + "#separator:tab\nhi\tyo\n", "txt")
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("hi", "yo")])
        self.assertEqual(warnings, [])
        cards, _ = flashdrill.parse_import_text(
            '"' + BOM + 'hi",yo\n', "csv")
        self.assertEqual(cards[0].question, "hi")

    def test_bom_deck_file_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "deck.md"
            path.write_bytes(
                (BOM + "## hi\nyo\n").encode("utf-8"))
            self.assertEqual(
                [(c.question, c.answer)
                 for c in flashdrill.parse_deck(path)],
                [("hi", "yo")])
            cards, _ = flashdrill.load_decks([path])
            self.assertEqual(len(cards), 1)
        backup = flashdrill.make_backup({}, {})
        parsed = flashdrill.parse_backup(BOM + json.dumps(backup))
        self.assertEqual(parsed["app_version"], "3.10.50")

    def test_strip_bom_only_at_start(self):
        self.assertEqual(flashdrill.strip_bom(BOM + BOM + "x"), "x")
        self.assertEqual(flashdrill.strip_bom("a" + BOM + "b"),
                         "a" + BOM + "b")
        self.assertEqual(flashdrill.strip_bom(None), "")


class CheckTypedTests(unittest.TestCase):
    def test_tolerant_correct(self):
        for typed, expected in [
                (" paris. ", "Paris"),
                ("NEW   york", "New York"),
                ("Ｈ２Ｏ", "H2O"),                    # full-width
                ("玉山", "玉山（3,952 公尺）"),        # parenthetical
                ("apple", "apple / 蘋果"),             # alternative
                ("git init", "`git init`"),
                ("don't", "dont")]:
            result = flashdrill.check_typed_answer(typed, expected)
            self.assertEqual(result["result"], "correct",
                             (typed, expected, result))

    def test_near_miss_spelling(self):
        for typed, expected in [("appel", "apple"),   # transposed
                                ("aple", "apple"),    # missing letter
                                ("cafe", "café"),     # accent slip
                                ("bananna", "banana")]:
            result = flashdrill.check_typed_answer(typed, expected)
            self.assertEqual(result["result"], "near",
                             (typed, expected, result))
            self.assertTrue(result["near"])
            self.assertFalse(result["correct"])

    def test_wrong_and_empty_and_short(self):
        self.assertEqual(
            flashdrill.check_typed_answer("xyz", "apple")["result"],
            "wrong")
        self.assertEqual(
            flashdrill.check_typed_answer("  ", "apple")["result"],
            "empty")
        # Very short answers: one slip is a different word.
        self.assertEqual(
            flashdrill.check_typed_answer("to", "go")["result"],
            "wrong")

    def test_edit_distance(self):
        self.assertEqual(flashdrill.edit_distance("apple", "apple"), 0)
        self.assertEqual(flashdrill.edit_distance("appel", "apple"), 1)
        self.assertEqual(flashdrill.edit_distance("", "abc"), 3)
        self.assertEqual(flashdrill.edit_distance("kitten", "sitting"), 3)

    def test_spell_hint_mask(self):
        hint = flashdrill.spell_hint("ice cream", "ise", reveals=2)
        self.assertEqual(hint["masked"], "ic_ _____")
        self.assertEqual(hint["letters"], 8)
        self.assertEqual(hint["first_diff"], 1)
        self.assertEqual(
            flashdrill.spell_hint("apple", "", reveals=99)["masked"],
            "apple")
        self.assertIsNone(
            flashdrill.spell_hint("apple", "apple")["first_diff"])


class TypedQueueTests(unittest.TestCase):
    def test_weakest_first_and_eligibility(self):
        cards = deck() + [
            Card("photo", "![x](assets/x.png)"),
            Card("same", "same"),
            Card("long", "x" * 70),
            Card("huge", "y" * 120)]
        stats = {cards[0].id: {"right": 9, "wrong": 1, "reps": 4,
                               "due": "2999-01-01"}}
        write = flashdrill.typed_queue(cards, stats, "write",
                                       today=TODAY)
        self.assertEqual(write[-1].question, "蘋果")  # mastered last
        self.assertIn("long", [c.question for c in write])
        self.assertNotIn("huge", [c.question for c in write])
        self.assertNotIn("photo", [c.question for c in write])
        self.assertNotIn("same", [c.question for c in write])
        spell = flashdrill.typed_queue(cards, stats, "spell",
                                       today=TODAY)
        self.assertNotIn("long", [c.question for c in spell])

    def test_limit_and_dedupe(self):
        cards = [Card(f"q{i}", f"a{i}") for i in range(30)]
        cards.append(cards[0])
        queue = flashdrill.typed_queue(cards, {}, "write", today=TODAY)
        self.assertEqual(len(queue), flashdrill.WRITE_ROUND_SIZE)
        self.assertEqual(len({c.id for c in queue}), len(queue))


class WriteSessionTests(unittest.TestCase):
    def test_flow_grades_once(self):
        session = flashdrill.TypedSession(deck(), mode="write")
        grades = []
        # Card 1: near (answer hidden), then right -> Hard.
        event = session.answer("appel")
        self.assertEqual(event["result"], "near")
        self.assertEqual(event["expected"], "")
        self.assertIsNone(event["grade"])
        event = session.answer("Apple")
        self.assertEqual(event["result"], "correct")
        grades.append(event["grade"])
        # Card 2: wrong shows answer, must copy correctly -> Again.
        event = session.answer("orange")
        self.assertEqual(event["result"], "wrong")
        self.assertEqual(event["expected"], "banana")
        self.assertEqual(session.phase, "copying")
        event = session.answer("banan")
        self.assertEqual(event["result"], "copy_wrong")
        self.assertIsNone(event["grade"])
        event = session.answer("banana")
        self.assertEqual(event["result"], "copy_correct")
        grades.append(event["grade"])
        # Card 3: clean -> Good.  Empty attempt does not count.
        self.assertEqual(session.answer(" ")["result"], "empty")
        event = session.answer("paris")
        grades.append(event["grade"])
        self.assertEqual(grades, [2, 1, 3])
        self.assertTrue(session.done)
        self.assertIsNone(session.answer("paris"))
        report = session.report()
        self.assertEqual(report["completed"], 3)
        self.assertEqual(report["first_try_correct"], 1)
        self.assertEqual(report["attempts"], 6)
        self.assertEqual(len(report["missed_cards"]), 2)

    def test_sm2_recorded_once_per_card(self):
        session = flashdrill.TypedSession(deck(), mode="write")
        stats, daily = {}, {}
        script = ["appel", "apple", "nope", "banana", "paris"]
        for typed in script:
            event = session.answer(typed)
            if event["grade"]:
                rec = stats.setdefault(event["card"].id,
                                       {"right": 0, "wrong": 0})
                flashdrill.sm2_update(rec, event["grade"], today=TODAY)
                flashdrill.record_review_day(daily, event["grade"],
                                             today=TODAY)
        self.assertEqual(len(stats), 3)
        self.assertEqual(daily[TODAY.isoformat()]["reviewed"], 3)
        self.assertEqual(
            sum(r["right"] + r["wrong"] for r in stats.values()), 3)


class SpellSessionTests(unittest.TestCase):
    def test_wrong_replays_and_reveals_letters(self):
        session = flashdrill.TypedSession(deck()[:1], mode="spell")
        self.assertEqual(session.hint()["masked"], "_____")
        event = session.answer("xyz")
        self.assertEqual(event["result"], "wrong")
        self.assertTrue(event["replay"])
        self.assertEqual(event["expected"], "")  # not shown yet
        self.assertEqual(event["hint"]["masked"], "a____")
        event = session.answer("appel")          # near: one more
        self.assertEqual(event["result"], "near")
        self.assertTrue(event["replay"])
        self.assertEqual(event["hint"]["masked"], "ap___")
        event = session.answer("apple")
        self.assertEqual(event["grade"], 1)      # had a wrong: Again
        self.assertTrue(session.done)

    def test_all_letters_revealed_becomes_copying(self):
        session = flashdrill.TypedSession(
            [Card("貓", "cat")], mode="spell")
        for _ in range(3):
            event = session.answer("zzz")
        self.assertEqual(session.phase, "copying")
        self.assertEqual(event["expected"], "cat")
        self.assertEqual(event["hint"]["masked"], "cat")
        event = session.answer("cat")
        self.assertEqual(event["result"], "copy_correct")
        self.assertEqual(event["grade"], 1)

    def test_clean_and_near_only_grades(self):
        session = flashdrill.TypedSession(deck()[:2], mode="spell")
        self.assertEqual(session.answer("apple")["grade"], 3)
        session.answer("bananna")
        self.assertEqual(session.answer("banana")["grade"], 2)

    def test_empty_and_ineligible(self):
        session = flashdrill.TypedSession(
            [Card("q", "x" * 70), Card("蘋果", "apple")], mode="spell")
        self.assertEqual(session.total, 1)  # long answer sits out
        self.assertEqual(session.answer("")["result"], "empty")
        self.assertEqual(session.attempts, 0)
        empty = flashdrill.TypedSession([], mode="spell")
        self.assertTrue(empty.done)
        self.assertEqual(empty.report()["accuracy"], 0.0)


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
        for token in ("self.btn_write", "self.btn_spell",
                      "def _toggle_typed_mode", "def _start_typed",
                      "def _submit_typed", "def _advance_typed",
                      "def _finish_typed", "def _speak_typed_answer",
                      "flashdrill.TypedSession",
                      "flashdrill.typed_queue",
                      '"write": "書寫"', '"spell": "拼字"',
                      '"write": "Write"', '"spell": "Spell"',
                      '"write": "keyboard"', '"spell": "speaker"'):
            self.assertIn(token, self.app)

    def test_desktop_records_sm2_once_at_finish(self):
        submit = self.app.split("def _submit_typed", 1)[1] \
            .split("def _advance_typed", 1)[0]
        self.assertIn('event["grade"]', submit)
        self.assertIn("schedule_update", submit)
        self.assertIn("record_review_day", submit)

    def test_mobile_buttons_and_panel(self):
        for token in ('id="write-mode"', 'id="spell-mode"',
                      'id="typed-panel"', 'id="typed-input"',
                      'id="typed-check"', 'id="typed-replay"',
                      'id="typed-mask"', 'id="typed-feedback"',
                      'id="typed-bar"'):
            self.assertIn(token, self.html)
        for token in ("function startTyped", "function submitTyped",
                      "function finishTyped", "function renderTyped",
                      "createTypedSession", "checkTypedAnswer",
                      "spellHint", "typedQueue", "stripBom",
                      'writeMode: "書寫模式"', 'spellMode: "拼字模式"',
                      "recordMastered(event.card, event.grade)"):
            self.assertIn(token, self.js)

    def test_apple_motion_tokens(self):
        block = self.css.split("v3.5.6: Write + Spell", 1)[1]
        self.assertIn("backdrop-filter:var(--glass-blur)", block)  # glass
        self.assertIn("border-radius:24px", block)          # radius
        self.assertIn("#typed-check:active,#typed-replay:active"
                      "{transform:scale(.94)",
                      block)                                # press
        self.assertIn("var(--spring", block)                # spring
        self.assertIn("prefers-reduced-motion", block)

    def test_card_tap_still_inert(self):
        self.assertNotIn("#card:active", self.css)
        self.assertIn("ONLY this button reveals", self.js)
        # Typed modes block the reveal/grade bypass on both UIs.
        self.assertIn('practiceKind === "write"', self.js)
        self.assertIn('self.practice_kind in ("write", "spell", "dictation", "test")',
                      self.app)

    def test_regression_guards(self):
        # Reveal never bypasses a typed round; theme rebuild keeps
        # the typed row; feedback timers ignore mode switches.
        reveal = self.app.split("def _reveal", 1)[1] \
            .split("def _show_hint", 1)[0]
        self.assertIn('self.practice_kind in ("write", "spell", "dictation", "test")',
                      reveal)
        rebuild = self.app.split("def _rebuild_ui", 1)[1] \
            .split("def _on_language", 1)[0]
        self.assertIn("self._set_typed_frame(True)", rebuild)
        self.assertIn('"_match_dialog"', rebuild)
        self.assertIn("self.typed is not session", self.app)
        self.assertIn("typed !== sessionAtAnswer", self.js)
        self.assertIn("current() !== cardAtAnswer", self.js)
        # Practice row fits: backup/goal have their own row.
        self.assertIn("backup_row = row(panel)", self.app)
        self.assertIn('"practice": "練習"', self.app)

    def test_version(self):
        self.assertEqual(flashdrill.__version__, "3.10.50")
        sw = (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8")
        self.assertIn("cardmark-v3.10.50", sw)
        self.assertIn('app_version: "3.10.50"', self.js)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [3.5.6]", changelog)
        for workflow in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github" / "workflows" / workflow) \
                .read_text(encoding="utf-8")
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed


if __name__ == "__main__":
    unittest.main()
