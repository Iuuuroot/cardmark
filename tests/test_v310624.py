"""v3.10.624: a symbol typed the plain way is graded
right in typed answers.

Paste split (v621), search (v622) and duplicate check
(v623) already read -> like the arrow symbol, but
typed-answer grading did not: -> for the arrow counted
as empty, a->b only near, and !=, <=, >=, +-5 for the
comparison / plus-minus symbols were marked wrong.
Typed and symbol spellings now share one canonical
form, phone and desktop; a negated arrow stays
distinct.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class TypedSymbolTest(unittest.TestCase):
    def test_typed_arrow_is_correct(self):
        for typed, expected in (
                ("->", "→"), ("a -> b", "a→b"),
                ("=>", "⇒"), ("<-", "←"),
                ("<->", "↔"), ("<=>", "⇔")):
            self.assertEqual(
                f.check_typed_answer(typed, expected)["result"],
                "correct", (typed, expected))

    def test_typed_comparison_is_correct(self):
        for typed, expected in (
                ("!=", "≠"), ("a<=b", "a ≤ b"),
                (">=", "≥"), ("+-5", "±5")):
            self.assertEqual(
                f.check_typed_answer(typed, expected)["result"],
                "correct", (typed, expected))

    def test_symbol_spelling_still_correct(self):
        self.assertEqual(
            f.check_typed_answer("a→b", "a -> b")["result"],
            "correct")
        self.assertEqual(f.normalize_typed_answer("→"), "→")
        self.assertEqual(f.normalize_typed_answer("≠"), "≠")

    def test_negated_arrow_stays_distinct(self):
        self.assertEqual(
            f.check_typed_answer("!->", "↛")["result"],
            "correct")
        self.assertNotEqual(
            f.normalize_typed_answer("!->"),
            f.normalize_typed_answer("->"))

    def test_plain_hyphen_unchanged(self):
        self.assertEqual(
            f.check_typed_answer("well known",
                                 "well-known")["result"],
            "correct")
        self.assertEqual(
            f.check_typed_answer("3 - 5", "3-5")["result"],
            "correct")
        self.assertNotEqual(
            f.normalize_typed_answer("a>b"),
            f.normalize_typed_answer("a>=b"))

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.624 typed symbol tests OK",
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
            self.assertNotIn("v3.10.619 —", text)


if __name__ == "__main__":
    unittest.main()
