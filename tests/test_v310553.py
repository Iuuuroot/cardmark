"""v3.10.553: import re-checked, the file written the
way it reads imports as the same file (plain words).

A MIME/plain-word format fell through to sniffing, a
person-labelled header row became a fake card, Anki
directives written #separator:\\t / 分號 / pipe columns /
#html:yes became cards, web-copy line separators glued
rows together, and a Quizlet separator named tab鍵/換行
stayed a literal string no file contains.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def imported(text, fmt=None):
    cards, warnings = f.parse_import_text(text, fmt=fmt)
    return [(c.question, c.answer, c.tags) for c in cards], warnings


class ImportSpellingTest(unittest.TestCase):
    def test_declared_format_wins_over_sniffing(self):
        cards, _ = imported("apple,蘋果\t好吃", "text/csv")
        self.assertEqual(cards, [("apple", "蘋果\t好吃", [])])
        cards, _ = imported(
            "apple\t蘋果,好吃", "text/tab-separated-values")
        self.assertEqual(cards, [("apple", "蘋果,好吃", [])])
        cards, _ = imported("apple,蘋果\t好吃", "試算表")
        self.assertEqual(cards[0][1], "蘋果\t好吃")
        cards, _ = imported(
            "apple\t蘋果,好吃", "tab-separated values")
        self.assertEqual(cards[0][1], "蘋果,好吃")

    def test_person_labelled_header_is_not_a_card(self):
        for header in (
                "Question:,Answer:,Tags:",
                "1. Question (front),2. Answer (back),3. Tag list",
                "Q / 題目,A / 答案,標籤",
                "question_text,answer_text,tag_list",
                "Prompt,Response,Labels",
                "Cue,Target,Keywords"):
            cards, warnings = imported(
                header + "\napple,蘋果,fruit", "csv")
            self.assertEqual(
                cards, [("apple", "蘋果", ["fruit"])], header)
            self.assertEqual(warnings, [], header)
        # Two columns stay a card, not a header.
        cards, _ = imported("question,answer", "csv")
        self.assertEqual(cards, [("question", "answer", [])])

    def test_directives_written_plainly(self):
        for text in ("#separator:\\t\napple\t蘋果",
                     "#separator:分號\napple;蘋果",
                     "#separator:pipe\n"
                     "#columns:Front|Back|Tags\n"
                     "apple|蘋果|fruit",
                     "#html:yes\n<b>apple</b>\t蘋果"):
            cards, warnings = imported(text)
            self.assertEqual(len(cards), 1, text)
            self.assertEqual(cards[0][:2], ("apple", "蘋果"))
            self.assertEqual(warnings, [], text)
        cards, _ = imported("#html:關閉\n<b>apple</b>\t蘋果")
        self.assertEqual(cards[0][0], "<b>apple</b>")
        # A directive-looking card stays data.
        cards, _ = imported("#separator:banana\t蘋果")
        self.assertEqual(cards[0][0], "#separator:banana")

    def test_web_copy_line_separators_split_rows(self):
        for sep in ("\u0085", "\u2028", "\u2029"):
            cards, _ = imported(
                f"apple\t蘋果{sep}banana\t香蕉", "tsv")
            self.assertEqual(
                [c[0] for c in cards], ["apple", "banana"])

    def test_quizlet_separator_plain_names(self):
        self.assertEqual(f.decode_separator("tab鍵"), "\t")
        self.assertEqual(f.decode_separator("逗號"), ",")
        self.assertEqual(f.decode_separator("分號"), ";")
        self.assertEqual(
            f.decode_separator("換行", "card"), "\n")
        # A custom full-width separator stays literal.
        self.assertEqual(f.decode_separator("；"), "；")
        cards, warnings = f.parse_quizlet_text(
            "apple\t蘋果\u2028banana\t香蕉", "tab鍵", "換行")
        self.assertEqual(
            [c.question for c in cards], ["apple", "banana"])
        self.assertEqual(warnings, [])

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("function importHeaderColumn(cell)", js)
        self.assertIn("function importFormatKind(fmt)", js)
        self.assertIn("mobile v3.10.553 import tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const imp = (t, fmt) => m.parseImportText(t, fmt, []).cards
  .map((c) => [c.q, c.a, c.tags]);
const out = {
  mimeCsv: imp("apple,蘋果\\t好吃", "text/csv"),
  mimeTsv: imp("apple\\t蘋果,好吃",
               "text/tab-separated-values"),
  header: imp("Prompt,Response,Labels\\napple,蘋果,fruit",
              "csv"),
  numbered: imp("1. Question (front),2. Answer (back)," +
                "3. Tag list\\napple,蘋果,fruit", "csv"),
  escape: imp("#separator:\\\\t\\napple\\t蘋果", null),
  zhSep: imp("#separator:分號\\napple;蘋果", null),
  pipeCols: imp("#separator:pipe\\n" +
                "#columns:Front|Back|Tags\\n" +
                "apple|蘋果|fruit", null),
  htmlOff: imp("#html:關閉\\n<b>apple</b>\\t蘋果", null),
  lineSep: imp("apple\\t蘋果\\u2028banana\\t香蕉", "tsv")
    .map((c) => c[0]),
  quizlet: m.parseQuizletText(
    "apple\\t蘋果\\u2028banana\\t香蕉", "tab鍵", "換行", [])
    .cards.map((c) => c.q),
  custom: m.decodeSeparator("；", "term"),
};
console.log(JSON.stringify(out));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["mimeCsv"],
                         [["apple", "蘋果\t好吃", []]])
        self.assertEqual(out["mimeTsv"],
                         [["apple", "蘋果,好吃", []]])
        self.assertEqual(out["header"],
                         [["apple", "蘋果", ["fruit"]]])
        self.assertEqual(out["numbered"], out["header"])
        self.assertEqual(out["escape"],
                         [["apple", "蘋果", []]])
        self.assertEqual(out["zhSep"], out["escape"])
        self.assertEqual(out["pipeCols"], out["header"])
        self.assertEqual(out["htmlOff"],
                         [["<b>apple</b>", "蘋果", []]])
        self.assertEqual(out["lineSep"], ["apple", "banana"])
        self.assertEqual(out["quizlet"], ["apple", "banana"])
        self.assertEqual(out["custom"], "；")

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
