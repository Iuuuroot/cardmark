"""v3.10.626: inf and sqrt(9) typed the plain way
find the symbol card in search.

Typed-answer grading already read inf for the
infinity symbol and sqrt(9) / sqrt 9 for the root,
but search did not: inf stayed inf while the symbol
folded to infinity, and sqrt(9) never matched sqrt9.
Those plain spellings now read as the symbol's typed
form, phone and desktop; info and a bare sqrt are
unchanged.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class SearchWordSymbolTest(unittest.TestCase):
    def test_inf_finds_infinity(self):
        self.assertEqual(f._search_fold("inf"), "infinity")
        self.assertEqual(f._search_fold("∞"), "infinity")
        self.assertEqual(f._search_fold("infinity"),
                         "infinity")
        self.assertEqual(f._search_tokens("inf"),
                         ["infinity"])
        self.assertEqual(f._search_fold("limit inf"),
                         "limit infinity")

    def test_sqrt_paren_finds_root(self):
        self.assertEqual(f._search_fold("sqrt(9)"),
                         "sqrt9)")
        self.assertEqual(f._search_fold("sqrt 9"), "sqrt9")
        self.assertEqual(f._search_fold("√9"), "sqrt9")
        self.assertEqual(f._search_tokens("sqrt(9)"),
                         ["sqrt9"])

    def test_plain_words_unchanged(self):
        self.assertEqual(f._search_fold("info"), "info")
        self.assertEqual(f._search_fold("pine"), "pine")
        self.assertEqual(f._search_fold("sqrt"), "sqrt")

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.626 search word symbol tests OK",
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
            self.assertNotIn("v3.10.621 —", text)


if __name__ == "__main__":
    unittest.main()
