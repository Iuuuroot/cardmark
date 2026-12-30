"""v3.10.507: search re-checked — the words you can see
and hear are the words you can find.

A photo's alt text was stripped with the picture, syntax
inside code was treated as live markup, half-width
katakana and vocalised Hebrew/Arabic were missed by the
plain spelling, and Chinese-separated keywords glued into
one token.  All read the same now, phone and desktop.
"""
import json
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()

CARDS = [
    flashdrill.Card("![red apple](assets/a.png)", "蘋果"),
    flashdrill.Card("`{{c1::Paris}}` syntax", "x"),
    flashdrill.Card(
        "```\n![cat](assets/cat.png)\n"
        "[docs](https://example.com/secret)\n```", "x"),
    flashdrill.Card(
        "![cat](data:image/png;base64,AAAA) "
        "{{occ:10,20,30,40:heart}}", "心臟"),
    flashdrill.Card("カタカナ", "x"),
    flashdrill.Card("ｶﾞｯｺｳ", "x"),
    flashdrill.Card("שָׁלוֹם", "peace"),
    flashdrill.Card("السَّلَام", "peace"),
    flashdrill.Card("apple banana", "蘋果 香蕉",
                    tags=["food"]),
    flashdrill.Card("don`t well﹘known", "x"),
    flashdrill.Card("10,20 coords", "x"),
    flashdrill.Card("① ㎡", "x"),
]


def found(query):
    return [c.question
            for c in flashdrill.search_cards(CARDS, query)]


class SearchVisibleWords(unittest.TestCase):
    def test_alt_text_counts_path_does_not(self):
        # The description a screen reader reads is a word
        # on the card; the file path is not.
        self.assertEqual(found("red"),
                         ["![red apple](assets/a.png)"])
        self.assertEqual(found("assets"),
                         [CARDS[2].question])  # code only
        self.assertEqual(found("AAAA"), [])
        # Prose cover/cloze syntax still never matches.
        self.assertEqual(found("occ"), [])
        self.assertEqual(found("heart"), [CARDS[3].question])

    def test_code_stays_literal(self):
        # A card teaching the syntax shows it as text.
        self.assertEqual(found("c1"), [CARDS[1].question])
        # Code cat, plus the prose photo whose alt is cat.
        self.assertEqual(found("cat"),
                         [CARDS[2].question, CARDS[3].question])
        self.assertEqual(found("secret"), [CARDS[2].question])

    def test_look_alike_spellings(self):
        self.assertEqual(found("かたかな"), ["カタカナ"])
        self.assertEqual(found("ｶﾀｶﾅ"), ["カタカナ"])
        self.assertEqual(found("がっこう"), ["ｶﾞｯｺｳ"])
        self.assertEqual(found("שלום"), ["שָׁלוֹם"])
        # Hebrew final letter typed as the ordinary letter.
        self.assertEqual(found("שלומ"), ["שָׁלוֹם"])
        self.assertEqual(found("السلام"), ["السَّلَام"])
        self.assertEqual(found("dont"),
                         ["don`t well﹘known"])
        self.assertEqual(found("wellknown"),
                         ["don`t well﹘known"])
        self.assertEqual(found("﹟food"),
                         ["apple banana"])

    def test_keyword_separators(self):
        self.assertEqual(found("apple，banana"),
                         ["apple banana"])
        self.assertEqual(found("蘋果、香蕉"),
                         ["apple banana"])
        self.assertEqual(found("#food；apple"),
                         ["apple banana"])
        self.assertEqual(found("**apple**"),
                         ["![red apple](assets/a.png)",
                          "apple banana"])
        # An ASCII comma stays literal: one token.
        self.assertEqual(
            flashdrill._search_tokens("10,20"), ["10,20"])
        self.assertEqual(found("10,20"), ["10,20 coords"])
        # Still no general NFKC.
        self.assertNotIn("① ㎡", found("1"))
        self.assertEqual(found("m2"), [])

    def test_mobile_mirror(self):
        self.assertIn(r"[\uff61-\uff9f]", JS)
        self.assertIn("[，、；]", JS)
        self.assertIn("imageSpans(out)", JS)
        self.assertIn("codeLines", JS)
        self.assertIn("mobile v3.10.507 search tests OK",
                      (ROOT / "tests/test_mobile.mjs")
                      .read_text())

    def test_version_consistent(self):
        version = flashdrill.__version__
        pkg = json.loads((ROOT / "package.json").read_text())
        self.assertEqual(pkg["version"], version)
        self.assertIn(f'version = "{version}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{version}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(
            JS.count(f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = (ROOT / ".github/workflows" / wf).read_text()
            self.assertIn(f"v{version} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
