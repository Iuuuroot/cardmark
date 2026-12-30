"""v3.10.460: search re-checked — typing variants find cards.

Accents, apostrophe/hyphen variants, katakana and zero-width
characters used to make search miss cards that were right
there, and #tag matched by substring (#body found the
#bodybuilding card).  Now folding joins those variants and
#tag is exact, on desktop and mobile alike.
"""
import json
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()

CARDS = [
    flashdrill.Card("don’t stop", "x", tags=["bodybuilding"]),
    flashdrill.Card("well known fact", "x", tags=["body"]),
    flashdrill.Card("café résumé", "x"),
    flashdrill.Card("apple\u200bpie", "x"),
    flashdrill.Card("カタカナ", "x"),
    flashdrill.Card("e-mail address", "x"),
    flashdrill.Card("hello", "x", tags=["數學"]),
    flashdrill.Card("① ㎡", "x"),
    flashdrill.Card("3.14 don't 12:30 C++", "x"),
]


def found(query):
    return [c.question
            for c in flashdrill.search_cards(CARDS, query)]


class SearchVariants(unittest.TestCase):
    def test_typing_variants_find_the_card(self):
        self.assertEqual(found("don't"), ["don’t stop",
                                          "3.14 don't 12:30 C++"])
        self.assertEqual(found("dont"), found("don't"))
        self.assertEqual(found("well-known"),
                         ["well known fact"])
        self.assertEqual(found("wellknown"),
                         ["well known fact"])
        self.assertEqual(found("cafe"), ["café résumé"])
        self.assertEqual(found("resume"), ["café résumé"])
        self.assertEqual(found("café"), ["café résumé"])
        self.assertEqual(found("applepie"), ["apple\u200bpie"])
        self.assertEqual(found("かたかな"), ["カタカナ"])
        self.assertEqual(found("カタカナ"), ["カタカナ"])
        self.assertEqual(found("email"), ["e-mail address"])
        self.assertEqual(found("e-mail"), ["e-mail address"])

    def test_tag_token_is_exact(self):
        # #body is the body tag, not bodybuilding; #數 is
        # not the 數學 tag.  A lone # finds tagged cards.
        self.assertEqual(found("#body"), ["well known fact"])
        self.assertEqual(found("#bodybuilding"),
                         ["don’t stop"])
        self.assertEqual(found("#數"), [])
        self.assertEqual(found("#數學"), ["hello"])
        self.assertEqual(len(found("#")), 3)
        # Plain words still search tag text as before.
        self.assertEqual(found("body"),
                         ["don’t stop", "well known fact"])

    def test_no_new_false_positives(self):
        # Still no NFKC: 1 does not match ①, m2 not ㎡, and
        # internal punctuation keeps its meaning.
        self.assertNotIn("① ㎡", found("1"))
        self.assertEqual(found("m2"), [])
        self.assertEqual(found("3.14"),
                         ["3.14 don't 12:30 C++"])
        self.assertEqual(found("12:30"),
                         ["3.14 don't 12:30 C++"])
        self.assertEqual(found("c++"),
                         ["3.14 don't 12:30 C++"])
        self.assertEqual(found("!!!"), [])

    def test_mobile_mirror(self):
        self.assertIn("tagSet", JS)
        self.assertIn('t.startsWith("#")', JS)
        self.assertIn(r"[\u0300-\u036f\u0591-\u05bd", JS)
        self.assertIn("ァ-ヶ", JS)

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
