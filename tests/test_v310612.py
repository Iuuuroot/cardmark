"""v3.10.612: search — a negated symbol keeps its negation.

The slash in ≠ / ≮ / ∉ is a combining mark (U+0338) once
decomposed, so the accent strip in _search_fold ate it:
"a ≠ b" folded to "a = b", searching a=b found the
not-equal card and a!=b found nothing — the opposite of
the typed form v3.10.581 promised.  Every slashed symbol
folded to the plain symbol it negates, phone and desktop.
Now each reads as ! plus its plain symbol, decomposed
spellings read the same, and ø still folds to o.
"""
import pathlib
import subprocess
import unicodedata
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class NegatedSearchTest(unittest.TestCase):
    def test_typed_forms(self):
        self.assertEqual(f._search_fold("≠"), "!=")
        self.assertEqual(f._search_fold("≮"), "!<")
        self.assertEqual(f._search_fold("≯"), "!>")
        self.assertEqual(f._search_fold("≰"), "!<=")
        self.assertEqual(f._search_fold("≱"), "!>=")
        self.assertEqual(f._search_fold("≉"), "!~=")
        self.assertEqual(f._search_fold("∉"), "!∈")
        self.assertEqual(f._search_fold("≢"), "!≡")
        self.assertEqual(f._search_fold("↛"), "!->")

    def test_every_slashed_symbol_keeps_negation(self):
        # No negated symbol may fold to its plain symbol.
        for cp in range(0x2100, 0x3000):
            ch = chr(cp)
            decomposed = unicodedata.normalize("NFD", ch)
            if len(decomposed) == 2 and \
                    ord(decomposed[1]) == 0x338:
                folded = f._search_fold(ch)
                self.assertTrue(
                    folded.startswith("!"),
                    f"U+{cp:04X} {ch} folded to {folded!r}")
                self.assertEqual(
                    folded,
                    "!" + f._search_fold(decomposed[0]))

    def test_decomposed_spelling_reads_the_same(self):
        self.assertEqual(f._search_fold("≠"), "!=")
        self.assertEqual(f._search_fold("≮"), "!<")
        self.assertEqual(f._search_fold("∉"), "!∈")

    def test_search_no_longer_inverts(self):
        cards = [f.Card("a ≠ b", "x"), f.Card("a = b", "y"),
                 f.Card("x ≮ 5", "z"), f.Card("x < 5", "w"),
                 f.Card("n ∉ S", "v"), f.Card("n ∈ S", "u")]
        found = lambda q: [c.question
                           for c in f.search_cards(cards, q)]
        self.assertEqual(found("a=b"), ["a = b"])
        self.assertEqual(found("a!=b"), ["a ≠ b"])
        self.assertEqual(found("x<5"), ["x < 5"])
        self.assertEqual(found("x!<5"), ["x ≮ 5"])
        self.assertEqual(found("n∈S"), ["n ∈ S"])
        self.assertEqual(found("n!∈S"), ["n ∉ S"])

    def test_letter_slash_and_accents_unchanged(self):
        # ø's slash is part of the letter; accents still drop.
        self.assertEqual(f._search_fold("ø"), "o")
        self.assertEqual(f._search_fold("café"), "cafe")
        self.assertEqual(f._search_fold("25°C"), "25degc")
        self.assertEqual(f._search_fold("ｶﾞ"), "が")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.612 search tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{version} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.607 —", notes)


if __name__ == "__main__":
    unittest.main()
