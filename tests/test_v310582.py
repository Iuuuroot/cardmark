"""v3.10.582: import re-checked, a separator inside
quotes is card text and a named separator reads its
full-width twin (plain words).

A semicolon file whose quoted questions contain commas
(or a comma file whose quoted questions contain tabs)
imported zero cards, every row skipped as an empty
answer, because the quoted separator stopped separator
detection.  Excel's sep line quoted or spelled out
(sep=";" / sep=tab) became a fake card.  Picking
colon/comma for pasted cards typed with a Chinese IME
(apple：蘋果) skipped every card.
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
    return [(c.question, c.answer) for c in cards], warnings


class QuotedSeparatorSniffTest(unittest.TestCase):
    def test_quoted_comma_semicolon_file(self):
        cards, warnings = imported(
            '"apple,red";蘋果\n"banana,yellow";香蕉\n',
            fmt="csv")
        self.assertEqual(cards, [("apple,red", "蘋果"),
                                 ("banana,yellow", "香蕉")])
        self.assertEqual(warnings, [])

    def test_quoted_tab_comma_file(self):
        cards, warnings = imported(
            '"apple\tred",蘋果\n"banana\tyellow",香蕉\n',
            fmt="txt")
        self.assertEqual(cards, [("apple\tred", "蘋果"),
                                 ("banana\tyellow", "香蕉")])
        self.assertEqual(warnings, [])

    def test_escaped_quote_inside(self):
        cards, _ = imported(
            '"a""b,c";蘋果\n"d,e";香蕉\n', fmt="csv")
        self.assertEqual(cards, [('a"b,c', "蘋果"),
                                 ("d,e", "香蕉")])

    def test_real_separator_still_wins(self):
        # A plain comma file whose answers contain
        # semicolons is untouched.
        cards, _ = imported(
            "apple,蘋果;好吃\nbanana,香蕉;好吃\n", fmt="csv")
        self.assertEqual(cards, [("apple", "蘋果;好吃"),
                                 ("banana", "香蕉;好吃")])


class SepLineTest(unittest.TestCase):
    def test_quoted_and_spelled_out(self):
        for text in ('sep=";"\napple;蘋果,好吃\n',
                     "sep=';'\napple;蘋果,好吃\n",
                     "sep=semicolon\napple;蘋果,好吃\n"):
            cards, warnings = imported(text, fmt="csv")
            self.assertEqual(cards, [("apple", "蘋果,好吃")],
                             text)
            self.assertEqual(warnings, [], text)
        cards, _ = imported("sep=tab\napple\t蘋果,好吃\n",
                            fmt="csv")
        self.assertEqual(cards, [("apple", "蘋果,好吃")])
        cards, _ = imported("sep=comma\napple,蘋果\n",
                            fmt="txt")
        self.assertEqual(cards, [("apple", "蘋果")])

    def test_sep_card_stays_data(self):
        cards, _ = imported("sep=banana\t蘋果\n")
        self.assertEqual(cards, [("sep=banana", "蘋果")])
        cards, _ = imported('sep=";"\t蘋果\n')
        self.assertEqual(cards, [('sep=";"', "蘋果")])


class QuizletFullWidthTwinTest(unittest.TestCase):
    def test_named_separator_reads_twin(self):
        cards, warnings = f.parse_quizlet_text(
            "apple：蘋果\nbanana:香蕉", term_sep="colon")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果"), ("banana", "香蕉")])
        self.assertEqual(warnings, [])
        cards, _ = f.parse_quizlet_text(
            "apple，蘋果", term_sep="comma")
        self.assertEqual(cards[0].answer, "蘋果")
        cards, _ = f.parse_quizlet_text(
            "apple｜蘋果", term_sep="pipe")
        self.assertEqual(cards[0].answer, "蘋果")

    def test_custom_separator_stays_literal(self):
        cards, warnings = f.parse_quizlet_text(
            "apple;蘋果", term_sep="；")
        self.assertEqual(cards, [])
        self.assertEqual(len(warnings), 1)
        cards, _ = f.parse_quizlet_text(
            "apple；蘋果", term_sep="；")
        self.assertEqual(cards[0].answer, "蘋果")


class MobileMirrorTest(unittest.TestCase):
    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.582 import tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const imp = (t, fmt) => m.parseImportText(t, fmt, []).cards
  .map((c) => [c.q, c.a]);
console.log(JSON.stringify({
  semi: imp('"apple,red";蘋果\\n"banana,yellow";香蕉\\n',
            "csv"),
  comma: imp('"apple\\tred",蘋果\\n', "txt"),
  sepQuoted: imp('sep=";"\\napple;蘋果,好吃\\n', "csv"),
  sepTab: imp("sep=tab\\napple\\t蘋果,好吃\\n", "csv"),
  sepCard: imp("sep=banana\\t蘋果\\n", null),
  quizColon: m.parseQuizletText(
    "apple：蘋果\\nbanana:香蕉", "colon", "newline", [])
    .cards.map((c) => [c.q, c.a]),
  quizCustom: m.parseQuizletText(
    "apple;蘋果", "；", "newline", []).cards.length,
}));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "semi": [["apple,red", "蘋果"],
                     ["banana,yellow", "香蕉"]],
            "comma": [["apple\tred", "蘋果"]],
            "sepQuoted": [["apple", "蘋果,好吃"]],
            "sepTab": [["apple", "蘋果,好吃"]],
            "sepCard": [["sep=banana", "蘋果"]],
            "quizColon": [["apple", "蘋果"],
                          ["banana", "香蕉"]],
            "quizCustom": 0,
        })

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
