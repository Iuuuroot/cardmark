"""v3.10.633: typed arrow/comparison displays as itself.

The plain-text cleanup behind MC options / Match tiles
stripped every ">" as Markdown quote markup: "->" showed
as "-", "=>" as "=", "a >= b" as "a = b", a lone ">"
vanished.  Math ">" now survives; "> quote" still strips.
"""
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class TypedArrowDisplayTest(unittest.TestCase):
    def test_speech_keeps_math_greater(self):
        for raw, want in [("->", "->"), ("=>", "=>"),
                          ("<->", "<->"), ("<=>", "<=>"),
                          ("!->", "!->"), ("a >= b", "a >= b"),
                          ("a > b", "a > b"), (">", ">"),
                          (">5", ">5"), (">=5", ">=5")]:
            self.assertEqual(f.speech_text(raw), want, raw)

    def test_quote_markup_still_strips(self):
        self.assertEqual(f.speech_text("> quote"), "quote")
        self.assertEqual(
            f.speech_text("![cat](a.jpg) **What** is {{this}}?"),
            "What is this?")

    def test_mc_option_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("arrow?", "->"), ("symbol?", "→"),
                 ("x", "apple"), ("y", "banana"),
                 ("z", "cherry")]]
        for seed in range(20):
            built = f.make_multiple_choice(
                pool[0], pool, rng=random.Random(seed))
            self.assertIn("->", built["options"])
            self.assertNotIn("-", built["options"])
            self.assertNotIn("→", built["options"])

    def test_match_tile_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("arrow?", "->"), ("symbol?", "→"),
                 ("x", "apple"), ("y", "banana"),
                 ("z", "cherry")]]
        board = f.match_board(pool, rng=random.Random(1))
        texts = [t["text"] for t in board["tiles"]]
        self.assertFalse("->" in texts and "→" in texts)
        self.assertNotIn("-", texts)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.633 typed arrow display tests OK",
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
            self.assertNotIn("v3.10.628 —", text)


if __name__ == "__main__":
    unittest.main()
