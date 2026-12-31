"""v3.10.623: duplicate check reads a typed arrow as
the arrow symbol.

Paste split (v621) and search (v622) already read
apple -> 蘋果 like apple → 蘋果, but duplicate
detection did not: the two spellings were different
questions, so the same card could be added twice.
Typed and symbol arrows now share one question key,
phone and desktop; a negated arrow stays distinct.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DuplicateArrowTest(unittest.TestCase):
    def test_typed_and_symbol_are_duplicates(self):
        cards = [f.Card("apple -> 蘋果", "x"),
                 f.Card("apple → 蘋果", "y")]
        self.assertEqual(len(f.duplicate_questions(cards)), 1)

    def test_all_arrow_spellings_share_a_key(self):
        for typed, symbol in (
                ("a->b", "a → b"), ("a=>b", "a ⇒ b"),
                ("a<-b", "a ← b"), ("a<->b", "a ↔ b"),
                ("a<=>b", "a ⇔ b")):
            self.assertEqual(f.normalize_question(typed),
                             f.normalize_question(symbol))

    def test_negated_arrow_stays_distinct(self):
        self.assertEqual(f.normalize_question("a !-> b"),
                         f.normalize_question("a ↛ b"))
        self.assertNotEqual(f.normalize_question("a !-> b"),
                            f.normalize_question("a -> b"))

    def test_plain_hyphen_unchanged(self):
        self.assertEqual(f.normalize_question("well-known"),
                         "well-known")
        self.assertNotEqual(
            f.normalize_question("well-known"),
            f.normalize_question("well known"))

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.623 duplicate arrow tests OK",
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
            self.assertNotIn("v3.10.618 —", text)


if __name__ == "__main__":
    unittest.main()
