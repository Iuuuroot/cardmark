"""v3.10.627: a typed comparison / root / pi /
infinity and its symbol are the same card for
duplicate detection.

Typed-answer grading (v624/v625) and search already
read !=, <=, >=, +-, ~=, sqrt9, pi and inf like
≠, ≤, ≥, ±, ≈, √9, π and ∞, but duplicate
detection folded only arrows (v623), so the same
card could be added twice.  Those spellings now
share one question key, phone and desktop; a
negated comparison stays distinct and pine/info
and a bare sqrt are unchanged.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DuplicateSymbolTest(unittest.TestCase):
    def test_typed_comparison_same_card(self):
        for typed, symbol in (
                ("a != b", "a ≠ b"), ("a<=b", "a ≤ b"),
                ("a >= b", "a≥b"), ("+-5", "±5"),
                ("~=3", "≈3")):
            self.assertEqual(f.normalize_question(typed),
                             f.normalize_question(symbol))

    def test_typed_word_symbol_same_card(self):
        for typed, symbol in (
                ("sqrt9", "√9"), ("sqrt(9)", "√9"),
                ("sqrt 9", "√9"), ("pi", "π"),
                ("2pi", "2π"), ("inf", "∞"),
                ("infinity", "∞")):
            self.assertEqual(f.normalize_question(typed),
                             f.normalize_question(symbol))

    def test_negated_comparison_distinct(self):
        self.assertEqual(f.normalize_question("a !< b"),
                         f.normalize_question("a ≮ b"))
        self.assertEqual(f.normalize_question("a !<= b"),
                         f.normalize_question("a ≰ b"))
        self.assertNotEqual(f.normalize_question("a !< b"),
                            f.normalize_question("a < b"))
        self.assertNotEqual(f.normalize_question("a != b"),
                            f.normalize_question("a = b"))

    def test_plain_words_unchanged(self):
        self.assertEqual(f.normalize_question("pine"),
                         "pine")
        self.assertEqual(f.normalize_question("info"),
                         "info")
        self.assertEqual(f.normalize_question("sqrt"),
                         "sqrt")
        self.assertEqual(
            f.normalize_question("well-known"),
            "well-known")

    def test_duplicate_group(self):
        cards = [f.Card("a != b", "x"),
                 f.Card("a ≠ b", "y"),
                 f.Card("sqrt9", "3"),
                 f.Card("√9", "3")]
        self.assertEqual(
            len(f.duplicate_questions(cards)), 2)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.627 duplicate symbol tests OK",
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
            self.assertNotIn("v3.10.622 —", text)


if __name__ == "__main__":
    unittest.main()
