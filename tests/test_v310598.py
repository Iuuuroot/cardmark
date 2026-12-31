"""v3.10.598: export re-checked, a cloze card exported to
CSV/Anki stays a cloze card.

A cloze card is stored as "[...] is capital" + answer
"Paris".  Markdown and share export restore the {{...}}
form, but CSV/Anki wrote [...] verbatim, so the card
re-imported as a plain card whose question literally
contains [...] and cloze was lost.  A plain card's literal
[...] must stay literal (flag only), and an ambiguous
multi-blank card stays exactly as given.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CLOZE = f.Card("[...] is capital", "Paris", ["geo"],
               "", 0, True, "hint")
MULTI = f.Card("[...] and [...]", "Paris; Lyon", [],
               "", 0, True)
PLAIN = f.Card("literal [...] here", "x")
AMBIGUOUS = f.Card("[...] plus [...]?", "only one", [],
                   "", 0, True)


class ClozeExport(unittest.TestCase):
    def test_csv_restores_cloze(self):
        out = f.export_cards([CLOZE, MULTI], "csv")
        self.assertIn("{{Paris}} is capital", out)
        self.assertIn("{{Paris}} and {{Lyon}}", out)
        back, warnings = f.parse_import_text(out)
        self.assertEqual(warnings, [])
        self.assertEqual(
            [(c.question, c.answer, c.cloze, c.hint)
             for c in back],
            [("[...] is capital", "Paris", True, "hint"),
             ("[...] and [...]", "Paris; Lyon", True, "")])

    def test_anki_restores_cloze(self):
        out = f.export_cards([CLOZE, MULTI], "anki")
        self.assertIn("{{Paris}} is capital\tParis\tgeo",
                      out)
        self.assertIn("{{Paris}} and {{Lyon}}", out)
        back, warnings = f.parse_import_text(out)
        self.assertEqual(warnings, [])
        self.assertEqual(
            [(c.question, c.answer, c.cloze)
             for c in back],
            [("[...] is capital", "Paris", True),
             ("[...] and [...]", "Paris; Lyon", True)])

    def test_plain_literal_and_ambiguous_unchanged(self):
        for fmt in ("csv", "anki"):
            out = f.export_cards([PLAIN, AMBIGUOUS], fmt)
            self.assertIn("literal [...] here", out)
            self.assertIn("[...] plus [...]?", out)
            self.assertNotIn("{{", out)
            back, _ = f.parse_import_text(out)
            self.assertEqual(
                [(c.question, c.cloze) for c in back],
                [("literal [...] here", False),
                 ("[...] plus [...]?", False)])

    def test_back_extra_still_hint(self):
        back, _ = f.parse_import_text(
            "{{Paris}} is capital\tExtra note\n")
        self.assertEqual(back[0].hint, "Extra note")
        back, _ = f.parse_import_text(
            "{{Paris}} and {{Lyon}}\tParis;Lyon\n")
        self.assertEqual(
            (back[0].answer, back[0].hint),
            ("Paris; Lyon", ""))

    def test_dict_shaped_cloze_card(self):
        card = {"q": "[...] is capital", "a": "Paris",
                "cloze": True}
        self.assertIn("{{Paris}} is capital",
                      f.export_cards([card], "csv"))
        self.assertIn("{{Paris}} is capital",
                      f.export_cards([card], "anki"))


class MobileMirror(unittest.TestCase):
    def test_mobile_cloze_export(self):
        script = """
import * as m from "./mobile/app.js";
const cards = [
  { q: "[...] is capital", a: "Paris", tags: ["geo"],
    cloze: true, hint: "hint" },
  { q: "[...] and [...]", a: "Paris; Lyon", cloze: true },
  { q: "literal [...] here", a: "x" },
  { q: "[...] plus [...]?", a: "only one", cloze: true }];
console.log(JSON.stringify(m.exportCardsCsv(cards)));
console.log(JSON.stringify(m.exportCardsAnki(cards)));
for (const text of [m.exportCardsCsv(cards),
                    m.exportCardsAnki(cards)]) {
  const back = m.parseImportText(text).cards;
  console.log(JSON.stringify(
    back.map((c) => [c.q, c.a, !!c.cloze])));
}
"""
        out = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT, capture_output=True, text=True,
            timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        lines = out.stdout.strip().splitlines()
        self.assertIn("{{Paris}} is capital", lines[0])
        self.assertIn("{{Paris}} and {{Lyon}}", lines[0])
        self.assertIn("literal [...] here", lines[0])
        self.assertIn("{{Paris}} is capital", lines[1])
        self.assertIn("{{Paris}} and {{Lyon}}", lines[1])
        expected = (
            '[["[...] is capital","Paris",true],'
            '["[...] and [...]","Paris; Lyon",true],'
            '["literal [...] here","x",false],'
            '["[...] plus [...]?","only one",false]]')
        self.assertEqual(lines[2], expected)
        self.assertEqual(lines[3], expected)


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
