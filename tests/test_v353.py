"""v3.5.4: mobile import never fails silently + more deck formats.

Real-device report: importing a .md file did nothing at all when
the file was not in Q:/A: format (parseDeck returned zero cards
and the handler silently skipped it).  The parser now also
accepts Question:/Answer:, 題目：/答案：, bold Q/A markers,
## heading cards, --- front/back blocks and bullet-list Q&A
(desktop flashdrill.parse_text mirrors mobile parseDeck), and
every mobile import path toasts on failure.
"""
import pathlib
import unittest

import flashdrill
_V = flashdrill.__version__
from flashdrill import parse_text

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP_JS = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")


def qa(cards):
    return [(c.question, c.answer) for c in cards]


class NewFormatParserTests(unittest.TestCase):
    def test_heading_cards(self):
        cards, issues = parse_text(
            "## 台灣最高的山？ #geo\n玉山（3,952 公尺）\n\n第二段說明。\n\n"
            "## 水的化學式？\nH2O\n")
        self.assertEqual(issues, [])
        self.assertEqual(qa(cards), [
            ("台灣最高的山？", "玉山（3,952 公尺）\n\n第二段說明。"),
            ("水的化學式？", "H2O")])
        self.assertEqual(cards[0].tags, ["geo"])

    def test_heading_section_before_explicit_cards(self):
        cards, issues = parse_text("## Geography\nQ: Capital?\nA: Paris\n")
        self.assertEqual(issues, [])
        self.assertEqual(qa(cards), [("Capital?", "Paris")])

    def test_bold_markers(self):
        cards, _ = parse_text(
            "**Q** Capital?\n**A** Paris\n\n**Q:** 2+2?\n**A:** 4\n")
        self.assertEqual(qa(cards), [("Capital?", "Paris"), ("2+2?", "4")])

    def test_word_markers_english_and_chinese(self):
        cards, _ = parse_text(
            "Question: Sky color?\nAnswer: Blue\n\n"
            "題目：水的化學式？\n答案：H2O\n提示：兩個氫\n標籤：science\n")
        self.assertEqual(qa(cards),
                         [("Sky color?", "Blue"), ("水的化學式？", "H2O")])
        self.assertEqual(cards[1].hint, "兩個氫")
        self.assertEqual(cards[1].tags, ["science"])

    def test_separator_front_back(self):
        cards, issues = parse_text(
            "台灣最高的山？\n---\n玉山\n---\n水的化學式？\n---\nH2O\n")
        self.assertEqual(issues, [])
        self.assertEqual(qa(cards),
                         [("台灣最高的山？", "玉山"), ("水的化學式？", "H2O")])

    def test_separator_between_explicit_cards_and_front_matter(self):
        cards, _ = parse_text(
            "---\ntitle: Deck\n---\nQ: One?\nA: 1\n---\nQ: Two?\nA: 2\n")
        self.assertEqual(qa(cards), [("One?", "1"), ("Two?", "2")])

    def test_bullet_list_qa(self):
        cards, _ = parse_text(
            "- 台灣最高的山？\n  - 玉山\n"
            "- 水的化學式？\n  H2O\n"
            "- 蘋果：apple\n"
            "- **香蕉**：banana\n")
        self.assertEqual(qa(cards), [
            ("台灣最高的山？", "玉山"), ("水的化學式？", "H2O"),
            ("蘋果", "apple"), ("**香蕉**", "banana")])

    def test_bullet_marker_cards(self):
        cards, _ = parse_text(
            "- Q: One?\n  - A: 1\n- 題目：二？\n  - 答案：2\n")
        self.assertEqual(qa(cards), [("One?", "1"), ("二？", "2")])

    def test_mixed_formats_one_deck(self):
        cards, issues = parse_text(
            "## Heading Q\nHeading A\n\n"
            "Question: Word Q\nAnswer: Word A\n\n"
            "- List Q\n  - List A\n\n"
            "Front text\n---\nBack text\n")
        self.assertEqual(issues, [])
        self.assertEqual(qa(cards), [
            ("Heading Q", "Heading A"), ("Word Q", "Word A"),
            ("List Q", "List A"), ("Front text", "Back text")])

    def test_classic_format_unchanged(self):
        cards, issues = parse_text(
            "# Title\n\nIntro prose.\n\nQ: One? #x\nHint: h\nA: 1\n\n"
            "Q: Cloze {{here}}.\n")
        self.assertEqual(issues, [])
        self.assertEqual(qa(cards), [("One?", "1"), ("Cloze [...].", "here")])
        self.assertEqual(cards[0].hint, "h")
        self.assertEqual(cards[0].tags, ["x"])

    def test_no_cards_is_empty_not_error(self):
        cards, issues = parse_text("just prose\nno cards here\n")
        self.assertEqual(cards, [])
        self.assertEqual(issues, [])


class MobileImportFeedbackTests(unittest.TestCase):
    def test_version_synced(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"cardmark-v{_V}",
                      (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8"))
        self.assertIn(f'app_version: "{_V}"', APP_JS)

    def test_md_import_toasts_on_zero_cards_and_errors(self):
        handler = APP_JS.split('$("import-file")')[1].split(
            '$("backup-export")')[0]
        self.assertIn("try {", handler)
        self.assertIn("catch (err)", handler)
        self.assertIn('t("importNoCards"', handler)
        self.assertIn('t("importFailed"', handler)
        self.assertIn('t("importedDeck"', handler)  # name + card count
        self.assertIn("switchDeck(firstNew)", handler)
        self.assertNotIn("if (!cards.length) continue;", handler)

    def test_failure_strings_bilingual_with_formats(self):
        for needle in ("沒有解析到卡片", "Q:/A:", "題目：/答案：",
                       "## 題目", "--- 分隔正反面", "- 條列問答",
                       "No cards parsed from", "Question:/Answer:",
                       "## heading", "--- front/back", "- bullet Q&A",
                       "匯入失敗", "Import failed for"):
            self.assertIn(needle, APP_JS)

    def test_csv_and_backup_imports_catch_errors(self):
        csv_handler = APP_JS.split('$("import-csv-file")')[1].split(
            '$("print-export")')[0]
        self.assertIn("try {", csv_handler)
        self.assertIn("catch (err)", csv_handler)
        self.assertIn('t("importFailed"', csv_handler)
        self.assertIn('t("importNone")', csv_handler)
        backup = APP_JS.split('$("backup-file")')[1].split(
            'function applyPendingBackup')[0]
        self.assertIn("catch (err)", backup)
        self.assertIn('t("backupBad"', backup)
        apply_fn = APP_JS.split("function applyPendingBackup")[1].split(
            '$("backup-merge")')[0]
        self.assertIn("catch (err)", apply_fn)
        self.assertIn('t("backupBad"', apply_fn)

    def test_photo_read_failure_toasts(self):
        self.assertIn("img.onerror", APP_JS)
        self.assertIn('t("photoBad")', APP_JS)


if __name__ == "__main__":
    unittest.main()
