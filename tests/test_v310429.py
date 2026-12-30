"""v3.10.429: import/export in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ImportSeparatorSniff(unittest.TestCase):
    def test_semicolon_csv_imports(self):
        # Excel in many locales saves .csv with ";": the
        # extension forced comma, zero cards landed and
        # every row was misreported as an empty answer.
        cards, warnings = flashdrill.parse_import_text(
            "apple;蘋果\nbanana;香蕉\n", fmt=".csv")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果"), ("banana", "香蕉")])
        self.assertEqual(warnings, [])

    def test_pipe_text_imports(self):
        cards, _ = flashdrill.parse_import_text(
            "apple|蘋果\nbanana|香蕉\n", fmt=".txt")
        self.assertEqual(len(cards), 2)

    def test_normal_files_untouched(self):
        # Comma file whose answers contain semicolons, and
        # a tab file, keep their real separator.
        cards, _ = flashdrill.parse_import_text(
            "apple,蘋果;好吃\nbanana,香蕉;黃色\n", fmt=".csv")
        self.assertEqual(cards[0].answer, "蘋果;好吃")
        cards, _ = flashdrill.parse_import_text(
            "apple\t蘋果;好吃\n", fmt=".txt")
        self.assertEqual(cards[0].answer, "蘋果;好吃")
        # No separator anywhere still imports nothing.
        cards, warnings = flashdrill.parse_import_text(
            "just one line\n", fmt=".csv")
        self.assertEqual(cards, [])
        self.assertTrue(warnings)

    def test_one_broken_row_warns_alone(self):
        cards, warnings = flashdrill.parse_import_text(
            "apple;蘋果\nbanana\ncherry;櫻桃\n", fmt=".csv")
        self.assertEqual([c.question for c in cards],
                         ["apple", "cherry"])
        self.assertEqual(len(warnings), 1)

    def test_plain_words_and_mobile_mirror(self):
        for text in (JS, APP):
            self.assertIn("逗號、分號或 Tab 分隔", text)
            self.assertIn(
                "separated by a comma, semicolon or tab", text)
        self.assertIn("function sniffImportSeparator", JS)
        self.assertIn(
            "separator = sniffImportSeparator(body, separator)",
            JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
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
