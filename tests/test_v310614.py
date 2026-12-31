"""v3.10.614: export — the first Anki card comes back.

An Anki export opens with #separator / #html directives,
so it has no header row, but re-import still ran header
detection on the first note: a q / a card tagged a/b (the
slash alternative maps to answer) or source / hint / tags
read as question/answer/answer or
question/answer/metadata, was eaten as a header, and the
next card lost its tags to the bogus column map, phone
and desktop.  A file that opened with Anki directives
now keeps its first row as a card; a plain sheet's header
row and an Excel sep= sheet still map by name.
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


class AnkiFirstCardTest(unittest.TestCase):
    def test_export_round_trip_first_card_kept(self):
        for tag in ("a/b", "source", "hint", "tags",
                    "a(b)", "chapter"):
            deck = [f.Card("q", "a", [tag], "", 0, False, ""),
                    f.Card("apple", "蘋果", ["food"],
                           "", 0, False, "")]
            got = cards(f.export_cards(deck, "anki"))
            self.assertEqual(
                [(c.question, c.answer, c.tags)
                 for c in got],
                [("q", "a", [tag]),
                 ("apple", "蘋果", ["food"])], tag)

    def test_any_directive_keeps_first_row(self):
        for head in ("#separator:tab\n", "#html:false\n",
                     "#tags column:3\n", "#deck:Food\n",
                     "#notetype:Basic\n"):
            got = cards(head + "q\ta\ta/b\n")
            self.assertEqual(
                [(c.question, c.answer, c.tags)
                 for c in got],
                [("q", "a", ["a/b"])], head)

    def test_global_tags_directive_keeps_first_row(self):
        got = cards("#tags:fruit\nq\ta\ta/b\n")
        self.assertEqual(got[0].question, "q")
        self.assertEqual(got[0].tags, ["a/b", "fruit"])

    def test_directive_full_name_header_still_maps(self):
        # A directive file that does carry a Front/Back/
        # Tags row keeps mapping by name; only the q/a
        # note row stopped reading as a header.
        got = cards("#separator:tab\n"
                    "Front\tBack\tTags\n"
                    "apple\t蘋果\tfood\n")
        self.assertEqual(
            [(c.question, c.tags) for c in got],
            [("apple", ["food"])])

    def test_plain_sheet_header_still_maps(self):
        got = cards("question,answer,source\n"
                    "apple,蘋果,x\n")
        self.assertEqual(
            [(c.question, c.tags) for c in got],
            [("apple", [])])
        got = cards("# my sheet\n"
                    "question,answer,tags\n"
                    "apple,蘋果,food\n")
        self.assertEqual(
            [(c.question, c.tags) for c in got],
            [("apple", ["food"])])

    def test_sep_sheet_header_still_maps(self):
        got = cards("sep=;\nquestion;answer;tags\n"
                    "apple;蘋果;food\n")
        self.assertEqual(
            [(c.question, c.tags) for c in got],
            [("apple", ["food"])])

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.614 export tests OK",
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
            self.assertNotIn("v3.10.609 —", notes)


if __name__ == "__main__":
    unittest.main()
