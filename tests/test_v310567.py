"""v3.10.567: import re-checked, Excel's sep= line declares
the separator, extra columns land in the hint and Anki
media syntax is not card text (plain words).

A "sep=;" first line was a skipped data row and sniffing
split on a comma inside the answer; a fifth column / Page
header / second Question column vanished silently although
the .apkg reader keeps extra fields as the hint; and
[sound:...] stayed literal while <img alt="cat"> lost its
alt text and the row was skipped as empty.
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
    return [(c.question, c.answer, c.tags, c.hint)
            for c in cards], warnings


class ImportDeclaredAndExtraTest(unittest.TestCase):
    def test_excel_sep_line_declares_separator(self):
        cards, warnings = imported("sep=;\napple;蘋果,好吃")
        self.assertEqual(cards, [("apple", "蘋果,好吃", [], "")])
        self.assertEqual(warnings, [])
        cards, warnings = imported("sep=\t\napple\t蘋果,好吃")
        self.assertEqual(cards[0][1], "蘋果,好吃")
        self.assertEqual(warnings, [])
        cards, _ = imported("sep=\\t\napple\t蘋果")
        self.assertEqual(cards[0][:2], ("apple", "蘋果"))
        cards, warnings = imported(" ｓｅｐ＝； \napple；蘋果")
        self.assertEqual(cards[0][:2], ("apple", "蘋果"))
        self.assertEqual(warnings, [])
        # A card that merely starts sep= stays data.
        cards, _ = imported("sep=banana\t蘋果")
        self.assertEqual(cards[0][0], "sep=banana")
        cards, _ = imported("sep=;\t蘋果")
        self.assertEqual(cards[0][0], "sep=;")

    def test_extra_columns_land_in_hint(self):
        cards, _ = imported("apple,蘋果,fruit,red,note2")
        self.assertEqual(cards[0][3], "red\nnote2")
        cards, _ = imported(
            "Question,Answer,Tags,Hint,Source,Page\n"
            "apple,蘋果,fruit,red,book,12")
        self.assertEqual(cards[0][3], "red\n12")
        cards, _ = imported(
            "Question,Question,Answer,Tags\n"
            "apple,second,蘋果,fruit")
        self.assertEqual(cards[0][3], "second")
        # Named metadata / special columns stay skipped.
        cards, _ = imported(
            "#separator:tab\n#guid column:1\n#tags column:5\n"
            "g1\tapple\t蘋果\tred\tfruit")
        self.assertEqual(cards, [("apple", "蘋果", ["fruit"],
                                  "red")])
        # Cloze back-extra is kept beside an existing hint.
        cards, _ = imported(
            "Paris is {{c1::capital}}\tback extra\tfruit\t"
            "hint text")
        self.assertEqual(cards[0][3], "hint text\nback extra")

    def test_anki_media_syntax_is_not_card_text(self):
        cards, _ = imported("apple [sound:apple.mp3]\t蘋果")
        self.assertEqual(cards[0][0], "apple")
        cards, warnings = imported(
            '<img src="cat.jpg" alt="cat">\t貓')
        self.assertEqual(cards[0][:2], ("cat", "貓"))
        self.assertEqual(warnings, [])
        cards, _ = imported(
            "<img src='x.png' alt='a &amp; b'>\t貓")
        self.assertEqual(cards[0][0], "a & b")
        # #html:false keeps the literal text.
        cards, _ = imported(
            "#html:false\napple [sound:x.mp3]\t蘋果")
        self.assertEqual(cards[0][0], "apple [sound:x.mp3]")

    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.567 import tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const imp = (t) => m.parseImportText(t, null, []);
const out = {
  sep: imp("sep=;\\napple;蘋果,好吃").cards
    .map((c) => [c.q, c.a]),
  sepWarn: imp("sep=;\\napple;蘋果,好吃").warnings,
  extra: imp("apple,蘋果,fruit,red,note2").cards[0].hint,
  page: imp("Question,Answer,Tags,Hint,Source,Page\\n" +
    "apple,蘋果,fruit,red,book,12").cards[0].hint,
  sound: imp("apple [sound:apple.mp3]\\t蘋果").cards[0].q,
  alt: imp('<img src="cat.jpg" alt="cat">\\t貓').cards[0].q,
};
console.log(JSON.stringify(out));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["sep"], [["apple", "蘋果,好吃"]])
        self.assertEqual(out["sepWarn"], [])
        self.assertEqual(out["extra"], "red\nnote2")
        self.assertEqual(out["page"], "red\n12")
        self.assertEqual(out["sound"], "apple")
        self.assertEqual(out["alt"], "cat")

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
