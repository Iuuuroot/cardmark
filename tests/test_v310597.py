"""v3.10.597: import re-checked, a quoted Anki directive
value and a #columns list written with \\t read the same.

#separator:"tab" / #html:'false' / #tags column:"3" failed
the exact-token check, so the directive became a card and
the file imported nothing; #tags:"fruit food" kept its
quotes in the tags; #columns:"Front,Back,Tags" lost the
tags column; #columns:Front\\tBack read as one unknown
column.  The sep= line learned quoted values in v3.10.582.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def cards(text):
    got, warnings = f.parse_import_text(text)
    return [(c.question, c.answer, c.tags) for c in got], warnings


class QuotedDirectives(unittest.TestCase):
    def test_separator_quoted(self):
        got, warnings = cards(
            '#separator:"tab"\napple\t蘋果\n')
        self.assertEqual(got, [("apple", "蘋果", [])])
        self.assertEqual(warnings, [])
        got, _ = cards("#separator:'semicolon'\napple;蘋果\n")
        self.assertEqual(got, [("apple", "蘋果", [])])

    def test_html_quoted(self):
        got, _ = cards(
            '#html:"false"\napple\tfish &amp; chips\n')
        self.assertEqual(
            got, [("apple", "fish &amp; chips", [])])

    def test_tags_quoted_no_quotes_in_tags(self):
        got, _ = cards('#tags:"fruit food"\napple\t蘋果\n')
        self.assertEqual(got, [("apple", "蘋果",
                                ["food", "fruit"])])

    def test_columns_quoted_keeps_tags(self):
        got, _ = cards(
            '#columns:"Front,Back,Tags"\napple,蘋果,fruit\n')
        self.assertEqual(got, [("apple", "蘋果", ["fruit"])])

    def test_tags_column_quoted(self):
        got, warnings = cards(
            '#tags column:"3"\napple\t蘋果\tfruit\n')
        self.assertEqual(got, [("apple", "蘋果", ["fruit"])])
        self.assertEqual(warnings, [])

    def test_columns_backslash_t(self):
        got, warnings = cards(
            "#separator:tab\n"
            "#columns:Front\\tBack\\tTags\n"
            "apple\t蘋果\tfruit\n")
        self.assertEqual(got, [("apple", "蘋果", ["fruit"])])
        self.assertEqual(warnings, [])

    def test_directive_looking_card_stays_data(self):
        got, _ = cards(
            '#separator:"tab"\tanswer\napple\t蘋果\n')
        self.assertEqual(got[0][0], '#separator:"tab"')
        got, _ = cards('#separator:"banana",蘋果\n')
        self.assertEqual(
            got, [('#separator:"banana"', "蘋果", [])])

    def test_plain_directives_unchanged(self):
        got, warnings = cards(
            "#separator:tab\n#columns:Front\tBack\tTags\n"
            "apple\t蘋果\tfruit\n")
        self.assertEqual(got, [("apple", "蘋果", ["fruit"])])
        self.assertEqual(warnings, [])


class MobileMirror(unittest.TestCase):
    def test_mobile_quoted_directives(self):
        script = """
import * as m from "./mobile/app.js";
const show = (t) => {
  const r = m.parseImportText(t);
  console.log(JSON.stringify(
    r.cards.map((c) => [c.q, c.a, c.tags])));
};
show('#separator:"tab"\\napple\\t蘋果\\n');
show('#html:"false"\\napple\\tfish &amp; chips\\n');
show('#tags:"fruit food"\\napple\\t蘋果\\n');
show('#columns:"Front,Back,Tags"\\napple,蘋果,fruit\\n');
show('#tags column:"3"\\napple\\t蘋果\\tfruit\\n');
show('#separator:tab\\n#columns:Front\\\\tBack\\\\tTags\\n'
  + 'apple\\t蘋果\\tfruit\\n');
show('#separator:"tab"\\tanswer\\napple\\t蘋果\\n');
"""
        out = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT, capture_output=True, text=True,
            timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        lines = out.stdout.strip().splitlines()
        self.assertEqual(lines, [
            '[["apple","蘋果",[]]]',
            '[["apple","fish &amp; chips",[]]]',
            '[["apple","蘋果",["food","fruit"]]]',
            '[["apple","蘋果",["fruit"]]]',
            '[["apple","蘋果",["fruit"]]]',
            '[["apple","蘋果",["fruit"]]]',
            '[["#separator:\\"tab\\"","answer",[]],'
            '["apple","蘋果",[]]]',
        ])


class Version(unittest.TestCase):
    def test_version_everywhere(self):
        version = f.__version__
        for path in ("package.json", "pyproject.toml",
                     "mobile/sw.js", "mobile/app.js",
                     "CHANGELOG.md",
                     ".github/workflows/build-apk.yml",
                     ".github/workflows/build-exe.yml"):
            self.assertIn(version, read(path), path)
        self.assertIn("plain words", read("CHANGELOG.md"))
        self.assertIn("Gemini photo cards",
                      read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
