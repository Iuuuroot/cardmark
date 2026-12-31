"""v3.10.552: search re-checked, the word you typed is
the word on the card (plain words).

An emoji typed with its variation selector or skin tone
found nothing on the plain card, invisible format marks
copied with a word glued it into a token that matched
nothing, on the phone Greek ᾳ was not found by typing αι
(desktop casefold already read it that way), a digit in
another script or raised/lowered was not the digit
typed, a thousands comma or a date's slash/dot was not
the plain number/date, and a NEL/file-separator query
glued into one token on the phone while desktop split
it.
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
    f.Card("heart ❤ wave 👋", "x"),
    f.Card("apple\u2060pie banana\u202a", "x"),
    f.Card("ᾳ ﬓ ᲀ ẛ", "x"),
    f.Card("١٢٣ १२३ H₂O x²", "x"),
    f.Card("1,000 people 2026-12-31", "x"),
    f.Card("1000 people 2026/12/31", "x"),
    f.Card("10,20 coords 3.14 ① ㎡", "x"),
    f.Card("apple banana", "x"),
]


def found(query):
    return [c.question
            for c in f.search_cards(CARDS, query)]


class SearchTypedWordTest(unittest.TestCase):
    def test_emoji_and_invisible_marks(self):
        self.assertEqual(found("❤️"), [CARDS[0].question])
        self.assertEqual(found("👋🏽"), [CARDS[0].question])
        self.assertEqual(found("applepie"),
                         [CARDS[1].question])
        self.assertEqual(found("banana"),
                         [CARDS[1].question, CARDS[7].question])
        # A keycap digit is the digit.
        self.assertEqual(
            [c.question for c in f.search_cards(
                [f.Card("1 one", "x")], "1️⃣")],
            ["1 one"])

    def test_casefold_expansions(self):
        for query in ("αι", "ᾳ", "մն", "в", "s"):
            self.assertIn(CARDS[2].question, found(query))

    def test_digits_read_as_digits(self):
        for query in ("123", "١٢٣", "H2O", "x2"):
            self.assertIn(CARDS[3].question, found(query))
        # Still no general NFKC.
        symbols = [f.Card("① ㎡", "x")]
        self.assertEqual(f.search_cards(symbols, "1"), [])
        self.assertEqual(f.search_cards(symbols, "m2"), [])

    def test_grouping_and_date_punctuation(self):
        self.assertEqual(found("1000"),
                         [CARDS[4].question,
                          CARDS[5].question])
        self.assertEqual(found("1,000"),
                         [CARDS[4].question,
                          CARDS[5].question])
        self.assertEqual(found("2026/12/31"),
                         [CARDS[4].question,
                          CARDS[5].question])
        self.assertEqual(found("2026.12.31"),
                         [CARDS[4].question,
                          CARDS[5].question])
        # A pair comma and a decimal point stay literal.
        self.assertEqual(f._search_tokens("10,20"), ["10,20"])
        self.assertEqual(found("10,20"), [CARDS[6].question])
        self.assertEqual(found("3.14"), [CARDS[6].question])

    def test_separator_query_splits_and_blank_browses(self):
        self.assertIn(CARDS[7].question,
                      found("apple\u0085banana"))
        self.assertIn(CARDS[7].question,
                      found("apple\u001cbanana"))
        self.assertEqual(len(found("\u0085")), len(CARDS))

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("searchQueryBlank", js)
        self.assertIn("SEARCH_DIGIT_ZEROS", js)
        self.assertIn("mobile v3.10.552 search tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const cards = [
  {q: "heart ❤ wave 👋", a: "x", tags: []},
  {q: "ᾳ ﬓ ᲀ ẛ", a: "x", tags: []},
  {q: "١٢٣ H₂O x²", a: "x", tags: []},
  {q: "1,000 people 2026-12-31", a: "x", tags: []},
  {q: "apple banana", a: "x", tags: []},
];
const n = (q) => m.searchCards(cards, q).length;
const out = {
  heart: n("❤️"), wave: n("👋🏽"), greek: n("αι"),
  armenian: n("մն"), cyrillic: n("в"), digits: n("123"),
  water: n("H2O"), square: n("x2"), grouped: n("1000"),
  date: n("2026/12/31"), nel: n("apple\\u0085banana"),
  blank: n("\\u0085"), paletteBlank:
    m.paletteFilter([{id: "a", label: "Apple"}],
                    "\\u0085").length,
  pair: m.searchTokens("10,20"),
};
console.log(JSON.stringify(out));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out, {
            "heart": 1, "wave": 1, "greek": 1,
            "armenian": 1, "cyrillic": 1, "digits": 2,
            "water": 1, "square": 1, "grouped": 1,
            "date": 1, "nel": 1, "blank": 5,
            "paletteBlank": 1, "pair": ["10,20"],
        })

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
