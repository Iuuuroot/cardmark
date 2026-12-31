"""v3.10.625: approx/root/pi/infinity typed the plain
way are graded right in typed answers.

Search already read sqrt9 and pi for the symbols, but
typed-answer grading did not: ~=3, sqrt9, sqrt(9), pi
and inf were marked wrong.  Those spellings now share
one canonical form, phone and desktop; pine, info and
a bare sqrt are unchanged.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class TypedWordSymbolTest(unittest.TestCase):
    def test_typed_approx_is_correct(self):
        self.assertEqual(
            f.check_typed_answer("~=3", "≈3")["result"],
            "correct")
        self.assertEqual(
            f.check_typed_answer("a ~= b", "a≈b")["result"],
            "correct")

    def test_typed_root_is_correct(self):
        for typed in ("sqrt9", "sqrt(9)", "sqrt 9",
                      "SQRT9"):
            self.assertEqual(
                f.check_typed_answer(typed, "√9")["result"],
                "correct", typed)

    def test_typed_pi_infinity_is_correct(self):
        for typed, expected in (
                ("pi", "π"), ("2pi", "2π"),
                ("inf", "∞"), ("infinity", "∞")):
            self.assertEqual(
                f.check_typed_answer(typed, expected)["result"],
                "correct", (typed, expected))

    def test_symbol_spelling_still_correct(self):
        self.assertEqual(
            f.check_typed_answer("√9", "sqrt9")["result"],
            "correct")
        self.assertEqual(f.normalize_typed_answer("π"), "π")
        self.assertEqual(f.normalize_typed_answer("∞"), "∞")

    def test_plain_words_unchanged(self):
        self.assertEqual(f.normalize_typed_answer("pine"),
                         "pine")
        self.assertEqual(f.normalize_typed_answer("info"),
                         "info")
        self.assertEqual(f.normalize_typed_answer("sqrt"),
                         "sqrt")
        self.assertNotEqual(
            f.normalize_typed_answer("~=3"),
            f.normalize_typed_answer("=3"))

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.625 typed word symbol tests OK",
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
            self.assertNotIn("v3.10.620 —", text)


if __name__ == "__main__":
    unittest.main()
