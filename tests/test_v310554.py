"""v3.10.554: export re-checked, the deck and card
written the way they read export as themselves.

A deck object lost its name in Markdown/print/share
export, the phone read 填空: 開啟 as not cloze while
desktop/share read it as cloze, web-copy line
separators stayed raw in Anki/Markdown fields, and
MIME/plain-word format names raised unknown format.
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
    {"q": "a\u2028b\u0085c\vd\fe", "a": "x",
     "填空": "開啟"},
    {"q": "The [...] end", "a": "Paris",
     "填空": "開啟"},
    {"q": "The [...] end", "a": "Paris",
     "cloze": "關閉"},
]
DECK = {"牌組名稱": ["My", "Deck"], "卡片": CARDS}


class ExportSpellingTest(unittest.TestCase):
    def test_deck_name_travels(self):
        self.assertTrue(
            f.export_cards(DECK, "md").startswith(
                "# My Deck\n\n"))
        self.assertIn(
            "<title>My Deck —",
            f.export_cards(DECK, "print"))
        pack = json.loads(f.export_cards(DECK, "share"))
        self.assertEqual(pack["name"], "My Deck")
        # A title stored as lines / {text: ...} reads too;
        # an explicit title still wins.
        for title in (["My", "Deck"], {"text": "My Deck"}):
            self.assertTrue(
                f.cards_to_deck_text(
                    [f.Card("q", "a")], title=title)
                .startswith("# My Deck\n\n"))
        self.assertTrue(
            f.cards_to_deck_text(
                DECK, title="Explicit")
            .startswith("# Explicit\n\n"))

    def test_cloze_alias_and_line_separators(self):
        anki = f.export_cards(CARDS, "anki")
        self.assertEqual(
            anki.splitlines()[2],
            "a<br>b<br>c<br>d<br>e\tx\t")
        self.assertEqual(len(anki.splitlines()), 5)
        deck = f.export_cards(CARDS, "md")
        self.assertIn("Q: a\nb\nc\nd\ne\nA: x", deck)
        self.assertIn("Q: The {{Paris}} end", deck)
        self.assertIn("Q: The [...] end", deck)
        # A mutated Card cloze reads the same way.
        card = f.Card("The [...] end", "Paris")
        card.cloze = "開啟"
        self.assertIn(
            "{{Paris}}", f.export_cards([card], "md"))
        card.cloze = "關閉"
        self.assertNotIn(
            "{{Paris}}", f.export_cards([card], "md"))

    def test_format_names_count(self):
        card = [f.Card("apple", "蘋果")]
        for alias, canon in [
                ("text/tab-separated-values", "anki"),
                ("text/html; charset=utf-8", "print"),
                ("application/json", "share"),
                ("text/markdown", "md"),
                ("csv檔案", "csv"), ("Anki匯出", "anki"),
                ("列印版", "print"),
                ("分享包.json", "share"),
                ("Markdown牌組", "md"),
                ("csv file", "csv"),
                ("anki-export", "anki"),
                ("print_html", "print"),
                (["csv"], "csv"),
                ({"格式": "列印"}, "print")]:
            got = f.export_cards(card, alias)
            want = f.export_cards(card, canon)
            if canon == "share":
                self.assertEqual(
                    json.loads(got)["card_count"], 1, alias)
            else:
                self.assertEqual(got, want, alias)
        with self.assertRaises(ValueError):
            f.export_cards(card, "pdf")

    def test_mobile_mirror(self):
        self.assertIn(
            "mobile v3.10.554 export tests OK",
            read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const cards = [
  { q: "a\\u2028b\\u0085c\\vd\\fe", a: "x",
    "填空": "開啟" },
  { q: "The [...] end", a: "Paris", "填空": "開啟" },
  { q: "The [...] end", a: "Paris", cloze: "關閉" }];
const deck = { "牌組名稱": ["My", "Deck"], "卡片": cards };
console.log(JSON.stringify({
  cloze: m.exportCardRows(cards).map((c) => c.cloze),
  anki: m.exportCardsAnki(cards),
  md: m.formatDeck(cards),
  named: m.formatDeck(deck),
  explicit: m.formatDeck(cards, "Explicit"),
}));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["cloze"], [True, True, False])
        self.assertTrue(out["anki"].startswith(
            "#separator:tab\n#html:true\n"
            "a<br>b<br>c<br>d<br>e\tx\t\n"))
        self.assertEqual(len(out["anki"].split("\n")), 6)
        self.assertIn("Q: a\nb\nc\nd\ne\nA: x", out["md"])
        self.assertIn("Q: The {{Paris}} end", out["md"])
        self.assertIn("Q: The [...] end", out["md"])
        self.assertTrue(out["named"].startswith(
            "# My Deck\n\n"))
        self.assertTrue(out["explicit"].startswith(
            "# Explicit\n\n"))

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
