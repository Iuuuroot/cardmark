"""v3.10.628: search keeps a comparison as a keyword.

Duplicate detection and typed-answer grading already
read !=, <=, >=, +- and ~= like the symbols, but
search trimmed a comparison standing alone to edge
punctuation: !=, <=, >= and ~= became "=", +- became
"+", so searching the not-equal symbol also found the
less-equal and approx cards, and !< / !> trimmed to
nothing.  A comparison, plus-minus or approx alone is
now a keyword, phone and desktop.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = [
    f.Card("a≠b", "not equal"),
    f.Card("a≤b", "less equal"),
    f.Card("a≥b", "greater equal"),
    f.Card("±5", "plus minus"),
    f.Card("≈3", "approx"),
    f.Card("a≮b", "not less"),
    f.Card("a≯b", "not greater"),
    f.Card("a=b", "equal"),
]


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def found(query):
    return [c.question for c in f.search_cards(CARDS, query)]


class SearchComparisonTest(unittest.TestCase):
    def test_comparison_alone_is_a_keyword(self):
        self.assertEqual(found("!="), ["a≠b"])
        self.assertEqual(found("≠"), ["a≠b"])
        self.assertEqual(found("<="), ["a≤b"])
        self.assertEqual(found("≤"), ["a≤b"])
        self.assertEqual(found(">="), ["a≥b"])
        self.assertEqual(found("+-"), ["±5"])
        self.assertEqual(found("±"), ["±5"])
        self.assertEqual(found("~="), ["≈3"])
        self.assertEqual(found("≈"), ["≈3"])

    def test_negated_comparison_alone(self):
        self.assertEqual(found("!<"), ["a≮b"])
        self.assertEqual(found("≮"), ["a≮b"])
        self.assertEqual(found("!>"), ["a≯b"])
        self.assertEqual(found("≯"), ["a≯b"])

    def test_spaced_comparison_finds_only_its_card(self):
        self.assertEqual(found("a != b"), ["a≠b"])
        self.assertEqual(found("a <= b"), ["a≤b"])
        self.assertEqual(found("a !< b"), ["a≮b"])

    def test_tokens_and_plain_equals(self):
        self.assertEqual(f._search_tokens("!="), ["!="])
        self.assertEqual(f._search_tokens("+-"), ["+-"])
        self.assertEqual(f._search_tokens("!<"), ["!<"])
        self.assertIn("a=b", found("="))

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.628 search comparison tests OK",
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
            self.assertNotIn("v3.10.623 —", text)


if __name__ == "__main__":
    unittest.main()
