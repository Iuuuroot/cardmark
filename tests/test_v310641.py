"""v3.10.641: a trailing ">" in answers displays as itself.

The plain-text cleanup behind MC options / Match tiles
kept a typed arrow/comparison mid-answer, but a ">"
after the last word stripped as Markdown quote markup:
"a >" showed as "a", "5 >" as "5", "<x>" as "<x".
"""
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TrailingGreaterDisplayTest(unittest.TestCase):
    def test_speech_keeps_trailing_greater(self):
        for raw in ["a >", "5 >", "a>", "5>", "<x>",
                    "x > y >", "蘋果 >", "蘋果>"]:
            self.assertEqual(f.speech_text(raw), raw, raw)

    def test_markup_and_neighbours_unchanged(self):
        self.assertEqual(f.speech_text("> quote"), "quote")
        self.assertEqual(f.speech_text("a > b"), "a > b")
        self.assertEqual(f.speech_text(">5"), ">5")
        self.assertEqual(f.speech_text("->"), "->")
        self.assertEqual(f.speech_text("a >="), "a >=")
        self.assertEqual(f.speech_text("a <"), "a <")

    def test_mc_option_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("greater?", "a >"), ("x", "a"),
                 ("y", "apple"), ("z", "banana"),
                 ("w", "cherry")]]
        for seed in range(20):
            built = f.make_multiple_choice(
                pool[0], pool, rng=random.Random(seed))
            self.assertIn("a >", built["options"])

    def test_match_tile_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("greater?", "5 >"), ("x", "apple"),
                 ("y", "banana"), ("z", "cherry")]]
        board = f.match_board(pool, rng=random.Random(1))
        texts = [t["text"] for t in board["tiles"]]
        self.assertIn("5 >", texts)

    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^3\.10\.\d+$")
        for rel in ["package.json", "pyproject.toml",
                    "mobile/sw.js", "mobile/app.js",
                    "installer/cardmark.iss"]:
            self.assertIn(f.__version__,
                          ROOT.joinpath(rel).read_text(
                              encoding="utf-8"), rel)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
