"""v3.10.637: single tilde (about/range) in answers displays.

The plain-text cleanup behind MC options / Match tiles
stripped every "~" as Markdown strikethrough: "~5"
showed as "5", "3~5" as "3 5", a lone "~" vanished.
"""
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TildeDisplayTest(unittest.TestCase):
    def test_speech_keeps_about_and_range(self):
        for raw in ["~5", "~ 5", "3~5", "3 ~ 5", "a~b",
                    "a ~ b", "~", "5~"]:
            self.assertEqual(f.speech_text(raw), raw, raw)

    def test_markup_still_strips(self):
        self.assertEqual(f.speech_text("~~struck~~"), "struck")
        self.assertEqual(f.speech_text("~x~"), "x")
        self.assertEqual(f.speech_text("~="), "~=")
        self.assertEqual(f.speech_text("a ~= b"), "a ~= b")

    def test_mc_option_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("about?", "~5"), ("x", "5"), ("y", "apple"),
                 ("z", "banana"), ("w", "cherry")]]
        for seed in range(20):
            built = f.make_multiple_choice(
                pool[0], pool, rng=random.Random(seed))
            self.assertIn("~5", built["options"])

    def test_match_tile_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("range?", "3~5"), ("x", "apple"),
                 ("y", "banana"), ("z", "cherry")]]
        board = f.match_board(pool, rng=random.Random(1))
        texts = [t["text"] for t in board["tiles"]]
        self.assertNotIn("3 5", texts)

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
