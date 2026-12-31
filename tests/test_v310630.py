"""v3.10.630: multiple choice keeps one correct option.

Duplicate detection, search and typed-answer grading
already read !=, <=, ->, pi, inf and sqrt(9) like the
symbols, but multiple choice only keyed plain numbers
that way: a card answering the not-equal sign could
offer != beside it, so two options were correct.  A
typed symbol and the symbol itself now share one
option key, phone and desktop.
"""
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class McSymbolOptionTest(unittest.TestCase):
    def test_typed_and_symbol_share_key(self):
        for symbol, typed in [
                ("≠", "!="), ("≤", "<="), ("≥", ">="),
                ("→", "->"), ("←", "<-"), ("⇒", "=>"),
                ("π", "pi"), ("∞", "inf"), ("√9", "sqrt(9)"),
                ("√9", "sqrt9"), ("±5", "+-5"),
                ("≈3", "~=3"), ("≮", "!<"), ("a≠b", "a != b"),
                ("a→b", "a->b")]:
            self.assertIsNotNone(f.mc_equiv_key(symbol), symbol)
            self.assertEqual(f.mc_equiv_key(symbol),
                             f.mc_equiv_key(typed), typed)

    def test_direction_and_negation_stay_distinct(self):
        self.assertNotEqual(f.mc_equiv_key("→"),
                            f.mc_equiv_key("←"))
        self.assertNotEqual(f.mc_equiv_key("->"),
                            f.mc_equiv_key("<-"))
        self.assertNotEqual(f.mc_equiv_key("≠"),
                            f.mc_equiv_key("≤"))
        self.assertNotEqual(f.mc_equiv_key("≮"),
                            f.mc_equiv_key("<"))

    def test_plain_words_unchanged(self):
        for word in ("Paris", "pine", "info", "sqrt",
                     "2026-13-01"):
            self.assertIsNone(f.mc_equiv_key(word), word)

    def test_typed_twin_never_distracts(self):
        cards = [f.Card(q, a) for q, a in [
            ("not equal?", "≠"), ("typed?", "!="),
            ("x", "≤"), ("y", "<="),
            ("z", "apple"), ("w", "banana")]]
        for seed in range(20):
            built = f.make_multiple_choice(
                cards[0], cards, rng=random.Random(seed))
            self.assertIn("≠", built["options"])
            self.assertNotIn("!=", built["options"])

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.630 mc symbol tests OK",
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
            self.assertNotIn("v3.10.625 —", text)


if __name__ == "__main__":
    unittest.main()
