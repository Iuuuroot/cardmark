"""v3.10.504: import re-checked, look-alike spelling imports
the same.

A full-width header row became a fake card, full-width Anki
directives were skipped or became data (columns reversed,
tags lost, #html:false ignored), a full-width separator in
the data imported zero cards, the desktop tags column glued
full-width-separated tags into one, a full-width format name
fell back to sniffing, and a full-width Quizlet separator
name/escape was unknown.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def cards(text, fmt=None):
    got, warnings = f.parse_import_text(text, fmt=fmt)
    return [(c.question, c.answer, c.tags, c.hint)
            for c in got], warnings


class V310504Import(unittest.TestCase):
    def test_look_alike_header_row_is_a_header(self):
        for header in (
                "Ｑｕｅｓｔｉｏｎ,Ａｎｓｗｅｒ,Ｔａｇｓ",
                "question\u200b,answer,tags",
                "question,back\u00a0extra,tags",
                "題目,答案,標籤"):
            got, warnings = cards(
                header + "\napple,蘋果,fruit\n")
            self.assertEqual(
                got, [("apple", "蘋果", ["fruit"], "")], header)
            self.assertEqual(warnings, [], header)

    def test_look_alike_directives(self):
        got, _ = cards("＃separator：ｔａｂ\napple\t蘋果\n")
        self.assertEqual(got, [("apple", "蘋果", [], "")])
        got, _ = cards(
            "#columns：Ｂａｃｋ\tＦｒｏｎｔ\tＴａｇｓ\n"
            "蘋果\tapple\tfruit\n")
        self.assertEqual(got, [("apple", "蘋果", ["fruit"], "")])
        got, _ = cards("#tags：Ｆｏｏｄ fruit，food\napple\t蘋果\n")
        self.assertEqual(got, [("apple", "蘋果",
                                ["food", "fruit"], "")])
        got, _ = cards("#html：false\n<b>apple</b>\t蘋果\n")
        self.assertEqual(got, [("<b>apple</b>", "蘋果", [], "")])
        got, _ = cards("#guid column：１\nx\tapple\t蘋果\n")
        self.assertEqual(got, [("apple", "蘋果", [], "")])
        # A directive-looking card stays data.
        got, _ = cards("#separator:tab\tanswer\n")
        self.assertEqual(got, [("#separator:tab", "answer",
                                [], "")])
        got, _ = cards("＃tag，answer\n")
        self.assertEqual(got, [("＃tag", "answer", [], "")])

    def test_look_alike_comments_skip(self):
        got, warnings = cards(
            "＃ just a note\napple\t蘋果\n＃ note\nbanana\t香蕉\n")
        self.assertEqual([g[0] for g in got], ["apple", "banana"])
        self.assertEqual(warnings, [])

    def test_full_width_separator_in_data(self):
        for sep in ("，", "；", "｜"):
            got, warnings = cards(
                f"apple{sep}蘋果\nbanana{sep}香蕉\n", fmt="csv")
            self.assertEqual(
                got, [("apple", "蘋果", [], ""),
                      ("banana", "香蕉", [], "")], sep)
            self.assertEqual(warnings, [], sep)
        # The expected separator present means no sniffing:
        # full-width punctuation inside an answer stays text.
        got, _ = cards("apple,蘋果，好吃\n", fmt="csv")
        self.assertEqual(got, [("apple", "蘋果，好吃", [], "")])

    def test_tags_column_full_width_separators(self):
        got, _ = cards("apple\t蘋果\tfruit，food；red｜blue\n")
        self.assertEqual(got[0][2],
                         ["blue", "food", "fruit", "red"])
        self.assertEqual(f._parse_import_tags("a，b；c"),
                         ["a", "b", "c"])

    def test_format_look_alike_spelling(self):
        for fmt in ("ＣＳＶ", "．ｃｓｖ", "csv.", " Csv "):
            got, _ = cards("apple,蘋果\t好吃\n", fmt=fmt)
            self.assertEqual(
                got, [("apple", "蘋果\t好吃", [], "")], fmt)
        got, _ = cards("apple\t蘋果,好吃\n", fmt="ＴＳＶ")
        self.assertEqual(got, [("apple", "蘋果,好吃", [], "")])

    def test_quizlet_separator_look_alike(self):
        got, warnings = f.parse_quizlet_text(
            "apple\t蘋果", "ｔａｂ", "ｎｅｗｌｉｎｅ")
        self.assertEqual(
            [(c.question, c.answer) for c in got],
            [("apple", "蘋果")])
        self.assertEqual(warnings, [])
        self.assertEqual(f.decode_separator("＼ｔ"), "\t")
        # A custom full-width separator stays literal.
        got, _ = f.parse_quizlet_text(
            "apple；蘋果", "；", "newline")
        self.assertEqual(
            [(c.question, c.answer) for c in got],
            [("apple", "蘋果")])

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("function importFold(text)", js)
        self.assertIn("function importHeaderKey(cell)", js)
        self.assertIn('"，", "；", "｜"', js)
        self.assertIn("globalTags = parseTagInput(tagsMatch[1])",
                      js)
        self.assertIn("importFold(fmt)", js)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{version} — ",
                          notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
