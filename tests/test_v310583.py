"""v3.10.583: export re-checked, an Anki question
starting with # stays a card and the file says how to
read it (plain words).

Anki ignores every line starting with # (a comment, or
a #key:value header at the top), so a question starting
"#fruit" or "#separator:comma" vanished in Anki
although CardMark re-import read it back; only the
#columns: spelling was escaped (v3.10.568).  The export
also carried no headers, so Anki guessed the separator
and, with Allow HTML off, showed <br> and entities
literally.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def card(q, a="ans", tags=()):
    return f.Card(q, a, list(tags), "", 0, False, "")


class AnkiHashQuestionTest(unittest.TestCase):
    def test_hash_question_escaped(self):
        out = f.export_cards([card("#fruit")], "anki")
        self.assertIn("&#35;fruit\tans\t\n", out)
        self.assertNotIn("\n#fruit\t", out)

    def test_directive_like_questions_escaped(self):
        for q in ("#separator:comma", "#html:false",
                  "#deck:MyDeck", "#tags column:3",
                  "## heading", "＃fruit"):
            out = f.export_cards([card(q)], "anki")
            rows = out.splitlines()[2:]
            self.assertEqual(len(rows), 1, q)
            self.assertFalse(rows[0].startswith("#"), q)
            self.assertFalse(rows[0].startswith("＃"), q)

    def test_round_trip_exact(self):
        cards = [card("#fruit", "a #x"),
                 card("#separator:comma", "蘋果"),
                 card("＃fruit", "line1\nline2", ["food"]),
                 card("&#35;fruit", "literal")]
        out = f.export_cards(cards, "anki")
        back, warnings = f.parse_import_text(out)
        self.assertEqual(
            [(c.question, c.answer, c.tags) for c in back],
            [(c.question, c.answer, c.tags) for c in cards])
        self.assertEqual(warnings, [])

    def test_answer_hash_stays_literal(self):
        out = f.export_cards([card("q", "#fruit")], "anki")
        self.assertIn("q\t#fruit\t\n", out)

    def test_headers_say_tab_and_html(self):
        out = f.export_cards(
            [card("q", "line1\nline2")], "anki")
        self.assertTrue(out.startswith(
            "#separator:tab\n#html:true\n"))
        self.assertIn("line1<br>line2", out)
        back, _ = f.parse_import_text(out)
        self.assertEqual(back[0].answer, "line1\nline2")

    def test_empty_export_stays_empty(self):
        self.assertEqual(f.export_cards([], "anki"), "")

    def test_mobile_mirror(self):
        script = """
const m = require(process.argv[1]);
const out = m.exportCardsAnki([
  { q: "#fruit", a: "a #x", tags: [] },
  { q: "＃fruit", a: "line1\\nline2", tags: ["food"] },
]);
const back = m.parseImportText(out, null, []).cards
  .map((c) => [c.q, c.a]);
console.log(JSON.stringify({
  out, back, empty: m.exportCardsAnki([]) }));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        got = json.loads(proc.stdout)
        self.assertTrue(got["out"].startswith(
            "#separator:tab\n#html:true\n&#35;fruit\t"))
        self.assertIn("&#65283;fruit\tline1<br>line2\tfood",
                      got["out"])
        self.assertEqual(got["back"],
                         [["#fruit", "a #x"],
                          ["＃fruit", "line1\nline2"]])
        self.assertEqual(got["empty"], "")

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
