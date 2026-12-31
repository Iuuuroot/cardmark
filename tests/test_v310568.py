"""v3.10.568: export re-checked, a web-copied line break
stays inside its card and a #columns: question stays a
card (plain words).

CSV export left the line separators import splits on raw
inside cells; U+0085 / U+2028 / U+2029 were not quoted, so
re-import split the row there and lost text, and VT / FF /
FS-GS-RS came back as replacement characters.  A question
reading like Anki's #columns: directive was eaten as that
directive on Anki re-import and the card vanished.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def imported(text):
    cards, _warnings = f.parse_import_text(text)
    return [(c.question, c.answer, c.hint) for c in cards]


class ExportSeparators(unittest.TestCase):
    def test_csv_separators_round_trip_as_line_breaks(self):
        for sep in ("\v", "\f", "\x1c", "\x1d", "\x1e",
                    "\x85", "\u2028", "\u2029", "\r", "\r\n"):
            card = f.Card(f"a{sep}b", "ans", ["t"],
                          f"s{sep}s", 0, False, f"h{sep}x")
            out = f.export_cards([card], "csv")
            self.assertNotIn(sep if sep != "\r\n" else "\x85",
                             out.replace("\r\n", ""))
            self.assertEqual(imported(out),
                             [("a\nb", "ans", "h\nx")], repr(sep))

    def test_csv_formula_after_separator_still_escaped(self):
        card = f.Card("\u2028=SUM(A1)", "ans")
        out = f.export_cards([card], "csv")
        self.assertIn("'=SUM(A1)", out.replace("\n", ""))
        self.assertEqual(imported(out)[0][1], "ans")

    def test_anki_columns_question_stays_a_card(self):
        for q in ("#columns:2", "#Columns : q",
                  "＃columns:2", " # columns:2",
                  "&#35;columns:2", "#separator:tab",
                  "#html:false"):
            out = f.export_cards([f.Card(q, "ans")], "anki")
            self.assertEqual(imported(out),
                             [(q.strip(), "ans", "")], q)

    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.568 export tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const csv = m.exportCardsCsv([{q: "a\\u2028b", a: "ans",
  tags: [], source: "s\\u0085s", hint: "h\\u2029x"}]);
const anki = m.exportCardsAnki(
  [{q: "#columns:2", a: "ans", tags: []}]);
const full = m.exportCardsAnki(
  [{q: "\\uff03columns:2", a: "ans", tags: []}]);
console.log(JSON.stringify({
  csv: m.parseImportText(csv).cards
    .map((c) => [c.q, c.a, c.hint]),
  anki: m.parseImportText(anki).cards
    .map((c) => [c.q, c.a]),
  full: m.parseImportText(full).cards
    .map((c) => [c.q, c.a]),
}));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["csv"], [["a\nb", "ans", "h\nx"]])
        self.assertEqual(out["anki"], [["#columns:2", "ans"]])
        self.assertEqual(out["full"],
                         [["＃columns:2", "ans"]])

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
