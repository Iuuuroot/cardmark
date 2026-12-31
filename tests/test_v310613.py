"""v3.10.613: import — a named metadata column is header
evidence, and vocabulary-sheet context columns are hints.

A question,answer,source (or id/guid/deck) sheet was not
read as having a header: named metadata ("ignore")
columns did not count toward the >=3 mapped header cells,
so the header row imported as a fake card and every
source value became a tag, phone and desktop.  Columns a
vocabulary sheet plainly labels (pronunciation, part of
speech, chapter, page, unit...) were unknown, same fake
card.  Now metadata counts, metadata is skipped, and
context columns land in the hint.  A plain two-column
question,answer row is still a card (v3.10.16) and an
unknown third column still does not make a header
(v3.10.20).
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def cards(text):
    return f.parse_import_text(text)[0]


class ImportHeaderTest(unittest.TestCase):
    def test_metadata_column_makes_header(self):
        for name in ("source", "id", "guid", "deck",
                     "created", "due", "來源", "牌組"):
            got = cards(f"question,answer,{name}\n"
                        "apple,蘋果,x\n")
            self.assertEqual(len(got), 1, name)
            self.assertEqual(got[0].question, "apple", name)
            self.assertEqual(got[0].tags, [], name)
            self.assertEqual(got[0].hint, "", name)

    def test_metadata_reordered_and_with_tags(self):
        got = cards("source,answer,question\n"
                    "book,蘋果,apple\n")
        self.assertEqual(
            [(c.question, c.answer) for c in got],
            [("apple", "蘋果")])
        got = cards("question,answer,tags,source\n"
                    "apple,蘋果,food,book\n")
        self.assertEqual(got[0].tags, ["food"])
        self.assertEqual(got[0].hint, "")

    def test_context_columns_kept_as_hint(self):
        for name in ("chapter", "page", "unit", "lesson",
                     "level", "pronunciation", "phonetic",
                     "part of speech", "pos",
                     "章節", "頁碼", "單元", "音標", "詞性"):
            got = cards(f"question,answer,{name}\n"
                        "apple,蘋果,x\n")
            self.assertEqual(len(got), 1, name)
            self.assertEqual(got[0].hint, "x", name)
            self.assertEqual(got[0].tags, [], name)

    def test_context_with_tags_both_kept(self):
        got = cards("question,answer,tags,chapter\n"
                    "apple,蘋果,food,3\n")
        self.assertEqual(got[0].tags, ["food"])
        self.assertEqual(got[0].hint, "3")

    def test_lookalikes_unchanged(self):
        # Two-column question,answer is still a card.
        self.assertEqual(
            len(cards("question,answer\napple,蘋果\n")), 2)
        # An unknown third column is not a header.
        got = cards("question,answer,xyz\napple,蘋果,x\n")
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0].question, "question")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.613 import tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{version} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.608 —", notes)


if __name__ == "__main__":
    unittest.main()
