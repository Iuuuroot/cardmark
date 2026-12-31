"""v3.10.634: negated comparison typed plain grades right.

Duplicate check, search, MC, Match and hints already read
!< / !> / !<= / !>= like the negated symbols, but typed
grading read !< as plain < and the symbol folded to empty.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class NegatedComparisonTypedTest(unittest.TestCase):
    def test_typed_is_symbol(self):
        for typed, symbol in [("!<", "≮"), ("!>", "≯"),
                              ("!<=", "≰"), ("!>=", "≱"),
                              ("a !< b", "a≮b"),
                              ("a !<= b", "a≰b"),
                              ("a!>=b", "a≱b")]:
            self.assertEqual(
                f.normalize_typed_answer(typed),
                f.normalize_typed_answer(symbol), typed)
            self.assertTrue(
                f.check_typed_answer(typed, symbol)["correct"],
                typed)
            self.assertTrue(
                f.check_typed_answer(symbol, typed)["correct"],
                symbol)

    def test_symbol_not_empty(self):
        for symbol in ("≮", "≯", "≰", "≱"):
            self.assertEqual(
                f.normalize_typed_answer(symbol), symbol)

    def test_plain_stays_different(self):
        for typed, symbol in [("<", "≮"), (">", "≯"),
                              ("<=", "≰"), (">=", "≱"),
                              ("!<", "<"), ("!>", ">")]:
            self.assertFalse(
                f.check_typed_answer(typed, symbol)["correct"],
                (typed, symbol))

    def test_existing_pairs_unchanged(self):
        for typed, symbol in [("!=", "≠"), ("<=", "≤"),
                              ("->", "→"), ("!->", "↛")]:
            self.assertTrue(
                f.check_typed_answer(typed, symbol)["correct"],
                typed)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.634 negated comparison tests OK",
            result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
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
            self.assertNotIn("v3.10.629 —", text)


if __name__ == "__main__":
    unittest.main()
