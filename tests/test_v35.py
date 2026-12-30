"""v3.5.1 complete card library tests (core + desktop state)."""
import json
import os
from unittest import mock
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


class ImportTests(unittest.TestCase):
    def test_csv_header_quotes_tags_hint(self):
        cards, warnings = flashdrill.parse_import_text(
            'question,answer,tags,hint\n"Hi, there",Hello,"greet;basic",'
            '"say ""hi"""\n', fmt="csv")
        self.assertEqual(warnings, [])
        self.assertEqual(cards[0].question, "Hi, there")
        self.assertEqual(cards[0].tags, ["basic", "greet"])
        self.assertEqual(cards[0].hint, 'say "hi"')

    def test_anki_tab_comments_html(self):
        text = ("#separator:tab\n#html:true\n#columns:Front\tBack\tTags\n"
                "Q<br>line\t<b>A</b> &amp; B\tx y\n")
        cards, warnings = flashdrill.parse_import_text(text, fmt="txt")
        self.assertEqual(warnings, [])
        self.assertEqual(cards[0].question, "Q\nline")
        self.assertEqual(cards[0].answer, "A & B")
        self.assertEqual(cards[0].tags, ["x", "y"])

    def test_chinese_header_and_positional_tsv(self):
        cards, _ = flashdrill.parse_import_text(
            "題目,答案,標籤\n台灣最高的山,玉山,geo\n", fmt="csv")
        self.assertEqual(cards[0].answer, "玉山")
        cards, _ = flashdrill.parse_import_text(
            "Q1\tA1\ttag1\nQ2\tA2\n", fmt="tsv")
        self.assertEqual([c.question for c in cards], ["Q1", "Q2"])

    def test_duplicates_and_empty_skipped(self):
        existing = [flashdrill.Card("Hello?", "Hi")]
        cards, warnings = flashdrill.parse_import_text(
            "question,answer,tags\nhello,Again,\n,NoQ\nNew,\nFresh,Yes\n",
            fmt="csv", existing=existing)
        self.assertEqual([c.question for c in cards], ["Fresh"])
        self.assertEqual(len(warnings), 3)
        self.assertTrue(any("duplicate" in w for w in warnings))

    def test_import_to_deck_roundtrip(self):
        cards, _ = flashdrill.parse_import_text(
            "Q,A,Tags\nOne,1,x\n", fmt="csv")
        deck = flashdrill.cards_to_deck_text(cards, "Mine")
        parsed, issues = flashdrill.parse_text(deck)
        self.assertEqual(issues, [])
        self.assertEqual(parsed[0].tags, ["x"])

    def test_cli_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.csv"
            out = Path(tmp) / "deck.md"
            src.write_text("question,answer,tags\nQ,A,\n", encoding="utf-8")
            self.assertEqual(
                flashdrill.main(["--import", str(src),
                                 "--output", str(out)]), 0)
            self.assertIn("Q: Q", out.read_text(encoding="utf-8"))


class LeechGoalHeatmapTests(unittest.TestCase):
    def test_leech_rules(self):
        self.assertTrue(flashdrill.is_leech({"wrong": 4, "right": 9}))
        self.assertTrue(flashdrill.is_leech(
            {"wrong": 2, "right": 1, "ease": 1.5}))
        self.assertFalse(flashdrill.is_leech(
            {"wrong": 1, "right": 0, "ease": 1.3}))
        self.assertFalse(flashdrill.is_leech(None))
        self.assertFalse(flashdrill.is_leech({"wrong": 3, "right": 5}))

    def test_filter_leeches(self):
        cards = [flashdrill.Card("a", "1"), flashdrill.Card("b", "2")]
        stats = {cards[0].id: {"wrong": 5, "right": 0}}
        self.assertEqual(
            flashdrill.filter_cards(cards, stats, leeches_only=True),
            [cards[0]])

    def test_goal_and_heatmap(self):
        today = date(2026, 12, 25)
        daily = {today.isoformat(): {"reviewed": 20, "correct": 18},
                 (today - timedelta(days=1)).isoformat():
                     {"reviewed": 3, "correct": 3}}
        goal = flashdrill.daily_goal_progress(daily, 20, today)
        self.assertTrue(goal["reached"])
        self.assertEqual(goal["ratio"], 1.0)
        self.assertEqual(flashdrill.clean_daily_goal("junk"), 20)
        self.assertEqual(flashdrill.clean_daily_goal(0), 1)
        heat = flashdrill.heatmap_data(daily, weeks=12, today=today)
        self.assertEqual(len(heat), 84)
        self.assertEqual(heat[-1]["level"], 4)
        self.assertTrue(heat[-1]["is_today"])
        self.assertEqual(heat[-2]["level"], 1)


class DuplicateTests(unittest.TestCase):
    def test_normalized_duplicate_question(self):
        cards, issues = flashdrill.parse_text(
            "Q: **Hello** world?\nA: one\n\n"
            "Q: hello   WORLD\nA: two\n")
        problems = flashdrill.check_cards(cards, issues)
        self.assertTrue(any("duplicate question" in str(p)
                            for p in problems))
        self.assertEqual(len(flashdrill.duplicate_questions(cards)), 1)


class DeckEditTests(unittest.TestCase):
    DECK = ("# Deck\n\nQ: ![photo](assets/cat.jpg)\n這是什麼？\n"
            "A: 貓\nHint: 喵\nTags: animal\n\n"
            "Q: Second\nA: 2\n\nProse after.\n")

    def test_replace_preserves_photo_and_prose(self):
        cards, _ = flashdrill.parse_text(self.DECK, "deck.md")
        out = flashdrill.replace_card_in_text(
            self.DECK, cards[0],
            "![photo](assets/cat.jpg)\n這是什麼動物？", "貓咪",
            "會喵喵叫", ["animal", "cute"])
        self.assertIn("![photo](assets/cat.jpg)", out)
        self.assertIn("A: 貓咪", out)
        self.assertIn("Hint: 會喵喵叫", out)
        self.assertIn("Tags: animal cute", out)
        self.assertIn("Prose after.", out)
        parsed, issues = flashdrill.parse_text(out)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(issues, [])

    def test_delete_and_bulk_tags(self):
        cards, _ = flashdrill.parse_text(self.DECK, "deck.md")
        out = flashdrill.add_tags_in_text(self.DECK, cards, ["new"])
        parsed, _ = flashdrill.parse_text(out)
        self.assertTrue(all("new" in c.tags for c in parsed))
        out = flashdrill.delete_cards_from_text(self.DECK, cards)
        self.assertNotIn("Q:", out)
        self.assertIn("# Deck", out)


class BrowserSortTests(unittest.TestCase):
    def test_sorts(self):
        cards = [flashdrill.Card("b", "2"), flashdrill.Card("a", "1"),
                 flashdrill.Card("c", "3")]
        stats = {cards[0].id: {"right": 1, "wrong": 3, "due": "2026-12-30"},
                 cards[1].id: {"right": 4, "wrong": 0, "due": "2026-12-20"}}
        self.assertEqual(
            [c.question for c in flashdrill.sort_cards(
                cards, stats, "added")], ["c", "a", "b"])
        self.assertEqual(
            [c.question for c in flashdrill.sort_cards(
                cards, stats, "accuracy")], ["b", "a", "c"])
        self.assertEqual(
            [c.question for c in flashdrill.sort_cards(
                cards, stats, "due")], ["c", "a", "b"])
        self.assertEqual(
            [c.question for c in flashdrill.sort_cards(
                cards, stats, "question")], ["a", "b", "c"])


class MarkdownPrintTests(unittest.TestCase):
    def test_segments_and_safe_html(self):
        html = flashdrill.markdown_to_html(
            "**bold** *it* `code` [ok](https://example.com) "
            "[bad](javascript:alert(1)) <script>x</script>\n"
            "- one\n- two")
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("<em>it</em>", html)
        self.assertIn("<code>code</code>", html)
        self.assertIn('href="https://example.com"', html)
        self.assertNotIn("javascript:", html)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("<li>• one</li>", html)

    def test_printable_html_bilingual_escaped(self):
        cards = [flashdrill.Card("<b>Q</b>", "**A**", ["x"], hint="h")]
        html = flashdrill.printable_html(cards, title="Mine")
        self.assertIn("字卡列印版 / Printable flashcards", html)
        self.assertIn("題目 / Question", html)
        self.assertIn("&lt;b&gt;Q&lt;/b&gt;", html)
        self.assertIn("<strong>A</strong>", html)
        self.assertIn("@media print", html)
        self.assertIn("Printable flashcards",
                      flashdrill.export_cards(cards, "print"))


class DesktopStateTests(unittest.TestCase):
    def test_edit_delete_bulk_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck.md"
            deck.write_text(
                "Q: One\nA: 1\n\nQ: Two\nA: 2\n", encoding="utf-8")
            state = app.AppState(stats_file=tmp / "stats.json")
            state.load_paths([deck])
            fresh = state.edit_card(state.cards[0], "One?", "一",
                                    "hint", ["num"])
            self.assertEqual(fresh.answer, "一")
            self.assertIn("A: 一", deck.read_text(encoding="utf-8"))
            state.bulk_add_tags(state.cards, ["bulk"])
            self.assertTrue(all("bulk" in c.tags for c in state.cards))
            state.bulk_favorite(state.cards[:1])
            self.assertTrue(state.is_favorite(state.cards[0]))
            self.assertEqual(state.delete_cards(state.cards[:1]), 1)
            self.assertEqual(len(state.cards), 1)
            src = tmp / "in.tsv"
            src.write_text("Q3\tA3\tx\nTwo\tdupe\n", encoding="utf-8")
            with mock.patch.dict(os.environ,
                                 {"CARDMARK_HOME": str(tmp / "home")}):
                _path, imported, warnings = state.import_file(src)
            self.assertEqual(len(imported), 1)
            self.assertTrue(any("duplicate" in w for w in warnings))

    def test_modes_and_strings(self):
        self.assertIn("leeches", app.MODES)
        for lang in ("zh", "en"):
            for key in ("mode_leeches", "browser", "edit_card",
                        "delete_card", "import_csv", "print_export",
                        "daily_goal", "heatmap"):
                self.assertIn(key, app.STRINGS[lang])
        self.assertEqual(app.CONTROL_ICONS["mode_leeches"], "missed")

    def test_version_synced(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"',
                      (ROOT / "pyproject.toml").read_text(
                          encoding="utf-8"))
        package = json.loads(
            (ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["version"], _V)
        self.assertIn(f"cardmark-v{_V}",
                      (ROOT / "mobile" / "sw.js").read_text(
                          encoding="utf-8"))
        mobile = (ROOT / "mobile" / "app.js").read_text(
            encoding="utf-8")
        self.assertIn(f'app_version: "{_V}"', mobile)
        self.assertIn("markdownToHtml", mobile)
        index = (ROOT / "mobile" / "index.html").read_text(
            encoding="utf-8")
        for marker in ('data-mode="leeches"', 'id="heatmap"',
                       'id="browser-sheet"', 'id="import-csv-file"',
                       'id="print-export"', 'id="edit-card"'):
            self.assertIn(marker, index)


if __name__ == "__main__":
    unittest.main()
