"""v3.10.461: import/export re-checked — wrong extension
still imports, common spreadsheet headers recognised.

A comma-separated .txt (Quizlet comma export) or a
tab-separated .csv imported zero cards, every row
misreported as an empty answer, because the extension
forced the separator.  Headers like 問題/解答 or
英文/中文/例句 landed as a junk card with the example
sentence as tags.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


def qa(text, fmt):
    cards, warnings = flashdrill.parse_import_text(text, fmt=fmt)
    return [(c.question, c.answer, c.tags, c.hint)
            for c in cards], warnings


class WrongExtensionSeparator(unittest.TestCase):
    def test_comma_txt_and_tab_csv_import(self):
        cards, warnings = qa(
            "apple,蘋果\nbanana,香蕉\n", "txt")
        self.assertEqual(
            [(q, a) for q, a, _t, _h in cards],
            [("apple", "蘋果"), ("banana", "香蕉")])
        self.assertEqual(warnings, [])
        cards, warnings = qa(
            "apple\t蘋果\nbanana\t香蕉\n", "csv")
        self.assertEqual(len(cards), 2)
        self.assertEqual(warnings, [])

    def test_answer_punctuation_does_not_steal(self):
        # The real separator comes first in the line;
        # punctuation inside the answer comes after it.
        for text, fmt in (
                ("apple,蘋果;好吃\nbanana,香蕉;黃色\n", "txt"),
                ("apple;蘋果,好吃\nbanana;香蕉,黃色\n", "txt"),
                ("apple\t蘋果;好吃\nbanana\t香蕉;黃色\n", "csv"),
                ("apple,蘋果;好吃\nbanana,香蕉;黃色\n", "csv"),
                ("apple;蘋果\nbanana;香蕉\n", "csv")):
            cards, _ = qa(text, fmt)
            self.assertEqual(cards[0][0], "apple", (text, fmt))
            self.assertTrue(cards[0][1].startswith("蘋果"),
                            (text, fmt))

    def test_normal_files_untouched(self):
        cards, _ = qa("apple,蘋果;好吃\n", "csv")
        self.assertEqual(cards[0][1], "蘋果;好吃")
        cards, _ = qa("apple\t蘋果,好吃\n", "txt")
        self.assertEqual(cards[0][1], "蘋果,好吃")
        cards, warnings = qa("just one line\n", "txt")
        self.assertEqual(cards, [])
        self.assertTrue(warnings)


class CommonHeaders(unittest.TestCase):
    def test_spreadsheet_headers_recognised(self):
        for header in ("問題,解答,標籤", "正面,背面,標籤",
                       "單詞,釋義,標籤"):
            cards, _ = qa(header + "\napple,蘋果,fruit\n", "csv")
            self.assertEqual(
                cards, [("apple", "蘋果", ["fruit"], "")],
                header)
        # 例句 is the hint, not tags; no junk header card.
        cards, _ = qa(
            "英文,中文,例句\napple,蘋果,An apple.\n", "csv")
        self.assertEqual(
            cards, [("apple", "蘋果", [], "An apple.")])
        cards, _ = qa(
            "English,Chinese,Example\napple,蘋果,An apple.\n",
            "csv")
        self.assertEqual(
            cards, [("apple", "蘋果", [], "An apple.")])


class MobileMirror(unittest.TestCase):
    def test_mobile_mirror(self):
        self.assertIn("function sniffImportSeparator", JS)
        self.assertIn('"解答": "a"', JS)
        self.assertIn('"正面": "q"', JS)
        # Dropped comma .txt reaches the import grammar.
        self.assertIn(r"/[\t,;|]|#separator:/i", JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f"cardmark-v{flashdrill.__version__}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
