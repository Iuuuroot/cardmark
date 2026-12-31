"""v3.10.540: export re-checked.

The card written the way restore reads it exports as
the same card: 題目/答案 dict cards, sides stored as
lines or {text: ...}, tags as one string or a map,
and a hint as lines exported as a header-only CSV, an
empty Anki file, a share pack with card_count 0 and a
print sheet with no rows on desktop, and crashed or
printed "[object Object]" on the phone.  The format
named the way the buttons read (tsv/txt/html/json/md,
列印/分享包/試算表) raised "unknown export format".
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CARDS = [
    {"題目": ["line1", "line2"], "答案": {"text": "ans"},
     "標籤": "food bar", "提示": ["h1", "h2"],
     "來源": "src"},
    {"q": "apple", "a": "蘋果",
     "tags": {"food": True, "bar": False}},
    None, "junk", {"q": "", "a": ""},
]


class V310540Export(unittest.TestCase):
    def test_dict_cards_export_every_format(self):
        csv_text = f.export_cards(CARDS, "csv")
        self.assertIn('"line1\nline2",ans,bar;food,src,'
                      '"h1\nh2"', csv_text)
        self.assertIn("apple,蘋果,food,,", csv_text)
        anki = f.export_cards(CARDS, "anki")
        self.assertIn("line1<br>line2\tans\tbar food", anki)
        self.assertIn("apple\t蘋果\tfood", anki)
        pack = json.loads(f.export_cards(CARDS, "share"))
        self.assertEqual(pack["card_count"], 2)
        self.assertEqual(pack["cards"][0]["question"],
                         "line1\nline2")
        self.assertIn("apple",
                      f.export_cards(CARDS, "print"))
        deck = f.export_cards(CARDS, "md")
        self.assertIn("Q: line1\nline2\nA: ans", deck)
        self.assertIn("Tags: bar food", deck)
        # Blank card keeps its CSV row (importer skips it
        # with a warning); junk entries sit out.
        self.assertEqual(csv_text.count("\r\n"), 4)

    def test_format_names_count(self):
        card = [f.Card("apple", "蘋果")]
        for alias, canon in [
                ("tsv", "anki"), ("txt", "anki"),
                (".txt", "anki"), ("anki txt", "anki"),
                ("html", "print"), ("列印", "print"),
                ("json", "share"), ("分享包", "share"),
                ("markdown", "md"), ("試算表", "csv"),
                ("excel", "csv"), ("text/csv", "csv")]:
            got = f.export_cards(card, alias)
            want = f.export_cards(card, canon)
            if canon == "share":
                self.assertEqual(
                    json.loads(got)["card_count"], 1, alias)
            else:
                self.assertEqual(got, want, alias)
        with self.assertRaises(ValueError):
            f.export_cards(card, "pdf")

    def test_export_tags_shapes(self):
        self.assertEqual(f._export_tags("food bar"),
                         ["bar", "food"])
        self.assertEqual(f._export_tags("solo"), ["solo"])
        self.assertEqual(
            f._export_tags({"food": True, "bar": False}),
            ["food"])
        self.assertEqual(
            f._export_tags([{"name": "food"}, ["bar"]]),
            ["food", "bar"])
        # Stored list keeps first spelling, as before.
        self.assertEqual(f._export_tags(["My Tag"]),
                         ["My_Tag"])

    def test_mutated_card_fields_heal(self):
        card = f.Card("apple", "蘋果")
        card.question = ["line1", "line2"]
        card.answer = {"text": "ans"}
        card.hint = ["h1", "h2"]
        card.tags = {"food": True}
        csv_text = f.export_cards([card], "csv")
        self.assertIn('"line1\nline2",ans,food,,'
                      '"h1\nh2"', csv_text)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const assert = require("assert");
const cards = [
  { "題目": ["line1", "line2"], "答案": { text: "ans" },
    "標籤": "food bar", "提示": ["h1", "h2"],
    "來源": "src" },
  { q: "apple", a: "蘋果",
    tags: { food: true, bar: false } },
  null, "junk", { q: "", a: "" }];
const csv = m.exportCardsCsv(cards);
assert.ok(csv.includes(
  '"line1\\nline2",ans,bar;food,src,"h1\\nh2"'), csv);
assert.ok(csv.includes("apple,蘋果,food,,"), csv);
assert.ok(!csv.includes("[object"), csv);
const anki = m.exportCardsAnki(cards);
assert.ok(anki.includes("line1<br>line2\\tans\\tbar food"),
          anki);
const deck = m.formatDeck(cards);
assert.ok(deck.includes("Q: line1\\nline2\\nA: ans"), deck);
assert.ok(deck.includes("Tags: bar food"), deck);
assert.deepStrictEqual(m.exportTags("food bar"),
                       ["bar", "food"]);
assert.deepStrictEqual(
  m.exportTags({ food: true, bar: false }), ["food"]);
assert.deepStrictEqual(
  m.exportTags([{ name: "food" }, ["bar"]]),
  ["food", "bar"]);
assert.deepStrictEqual(m.exportTags(["My Tag"]),
                       ["My_Tag"]);
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"- **v{v} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
