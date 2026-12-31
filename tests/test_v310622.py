"""v3.10.622: search reads a typed arrow as the arrow.

Paste split already read apple -> 蘋果 / apple =>
蘋果 like → / ⇒, but search folded a->b to a>b and
apple->蘋果 / a => b found nothing; an arrow alone
was trimmed as punctuation.  Typed and symbol arrows
now read the same, phone and desktop.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = [
    f.Card("apple → 蘋果", "fruit"),
    f.Card("a ⇒ b", "implies"),
    f.Card("x ← y", "from"),
    f.Card("p ⇔ q", "iff"),
    f.Card("well-known", "famous"),
]


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def found(query):
    return [c.question for c in f.search_cards(CARDS, query)]


class SearchArrowTest(unittest.TestCase):
    def test_typed_arrow_finds_symbol_card(self):
        self.assertEqual(found("apple->蘋果"),
                         ["apple → 蘋果"])
        self.assertEqual(found("a => b"), ["a ⇒ b"])
        self.assertEqual(found("a=>b"), ["a ⇒ b"])
        self.assertEqual(found("x<-y"), ["x ← y"])
        self.assertEqual(found("p<=>q"), ["p ⇔ q"])

    def test_symbol_arrow_still_finds(self):
        self.assertEqual(found("apple → 蘋果"),
                         ["apple → 蘋果"])
        self.assertEqual(found("a⇒b"), ["a ⇒ b"])

    def test_arrow_alone_is_a_keyword(self):
        self.assertIn("apple → 蘋果", found("->"))
        self.assertIn("apple → 蘋果", found("→"))
        self.assertIn("a ⇒ b", found("=>"))
        self.assertIn("a ⇒ b", found("⇒"))

    def test_fold_and_negation(self):
        self.assertEqual(f._search_fold("a->b"), "a->b")
        self.assertEqual(f._search_fold("a→b"), "a->b")
        self.assertEqual(f._search_fold("↛"), "!->")
        self.assertEqual(found("wellknown"),
                         ["well-known"])

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.622 search arrow tests OK",
            result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.617 —", text)


if __name__ == "__main__":
    unittest.main()
