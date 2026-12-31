"""v3.10.541: print re-checked.

The deck written the way restore reads it prints as
the same deck: on the phone an alias card printed as
a blank row while desktop printed the card, junk
counted in the header, a lines/{text} title printed
"[object Object]", and 簡體中文 / cht read as
English; a deck object, a {key: card} map or one
bare card printed/exported as an empty sheet on
both sides, without its own name.
"""
import pathlib
import re
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


ALIAS = [
    {"題目": ["line1", "line2"], "答案": {"text": "ans"},
     "標籤": "food bar", "提示": ["h1", "h2"]},
    None, "junk", {"q": "", "a": ""},
]


class V310541Print(unittest.TestCase):
    def test_alias_cards_print_and_junk_sits_out(self):
        sheet = f.printable_html(ALIAS)
        for text in ("line1", "line2", "#food", "h1"):
            self.assertIn(text, sheet)
        # Alias card + the blank card row; junk sits out
        # of the header count too.
        self.assertIn("· 2 張", sheet)

    def test_deck_map_and_bare_card_print(self):
        deck = {"牌組名稱": "My Deck", "卡片": ALIAS}
        sheet = f.printable_html(deck)
        self.assertIn("line1", sheet)
        self.assertIn("My Deck", sheet)
        for cards in ({"c1": {"q": "apple", "a": "x"}},
                      {"q": "apple", "a": "x"},
                      {"title": "T",
                       "items": [{"q": "apple", "a": "x"}]}):
            self.assertIn("apple", f.printable_html(cards))
        # The same container exports, not just prints.
        self.assertIn("apple,x,,,",
                      f.export_cards(deck | {
                          "卡片": [{"q": "apple", "a": "x"}]},
                          "csv"))
        self.assertIn("尚無字卡", f.printable_html("junk"))

    def test_title_shapes_and_explicit_title_wins(self):
        card = [f.Card("q", "a")]
        for title in (["My", "Deck"], {"text": "My Deck"},
                      {"name": "My Deck"}):
            sheet = f.printable_html(card, title=title)
            self.assertIn("<title>My Deck —", sheet)
        deck = {"name": "My Deck",
                "cards": [{"q": "q", "a": "a"}]}
        self.assertIn("<title>Other —",
                      f.printable_html(deck, title="Other"))
        self.assertIn("<title>My Deck —",
                      f.printable_html(deck))

    def test_language_shapes(self):
        card = [f.Card("q", "a")]
        for lang in ("簡體中文", "cht", {"text": "zh"}):
            sheet = f.printable_html(card, language=lang)
            self.assertIn('<html lang="zh-Hant"', sheet, lang)
        for lang in ("英文", ["en"]):
            sheet = f.printable_html(card, language=lang)
            self.assertIn('<html lang="en"', sheet, lang)

    def test_linked_images_alias_card(self):
        self.assertEqual(f._print_linked_images(
            [{"題目": "![alt](assets/pic.png)",
              "答案": "a"}]), 1)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const assert = require("assert");
const alias = [
  { "題目": ["line1", "line2"], "答案": { text: "ans" },
    "標籤": "food bar", "提示": ["h1", "h2"] },
  null, "junk", { q: "", a: "" }];
let sheet = m.printableHtml(alias);
for (const text of ["line1", "line2", "#food", "h1"])
  assert.ok(sheet.includes(text), text);
assert.ok(sheet.includes("· 2 張"), sheet);
assert.ok(!sheet.includes("[object"), sheet);
sheet = m.printableHtml(
  { "牌組名稱": "My Deck", "卡片": alias });
assert.ok(sheet.includes("line1"), sheet);
assert.ok(sheet.includes("My Deck"), sheet);
for (const cards of [{ c1: { q: "apple", a: "x" } },
                     { q: "apple", a: "x" },
                     { title: "T",
                       items: [{ q: "apple", a: "x" }] }])
  assert.ok(m.printableHtml(cards).includes("apple"));
assert.ok(m.exportCardsCsv(
  { name: "D", cards: [{ q: "apple", a: "x" }] })
  .includes("apple,x,,,"));
assert.ok(m.printableHtml("junk").includes("尚無字卡"));
for (const title of [["My", "Deck"], { text: "My Deck" },
                     { name: "My Deck" }])
  assert.ok(m.printableHtml([{ q: "q", a: "a" }], title)
    .includes("<title>My Deck —"), JSON.stringify(title));
const deck = { name: "My Deck",
               cards: [{ q: "q", a: "a" }] };
assert.ok(m.printableHtml(deck, "Other")
  .includes("<title>Other —"));
assert.ok(m.printableHtml(deck)
  .includes("<title>My Deck —"));
for (const lang of ["簡體中文", "cht", { text: "zh" }])
  assert.ok(m.printableHtml([{ q: "q", a: "a" }], "T", lang)
    .includes('<html lang="zh-Hant"'), JSON.stringify(lang));
for (const lang of ["英文", ["en"]])
  assert.ok(m.printableHtml([{ q: "q", a: "a" }], "T", lang)
    .includes('<html lang="en"'), JSON.stringify(lang));
assert.equal(m.printLinkedImages(
  [{ "題目": "![alt](assets/pic.png)", "答案": "a" }]), 1);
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
