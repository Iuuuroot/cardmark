"""v3.10.636: star/hash/underscore/bar in answers display.

The plain-text cleanup behind MC options / Match tiles
stripped "*", "#", "_" and "|" as Markdown: "2*3" showed
as "2 3", "C#" as "C", "a_b" as "a b", "|x|" as "x".
"""
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class AnswerMarksDisplayTest(unittest.TestCase):
    def test_speech_keeps_answer_marks(self):
        for raw in ["2*3", "a * b", "C#", "F# note", "a_b",
                    "x|y", "|x|", "*", "#", "_", "|", "#5"]:
            self.assertEqual(f.speech_text(raw), raw, raw)

    def test_markdown_still_strips(self):
        self.assertEqual(f.speech_text("**bold**"), "bold")
        self.assertEqual(f.speech_text("_ital_"), "ital")
        self.assertEqual(f.speech_text("# heading"), "heading")
        self.assertEqual(f.speech_text("| a | b |"), "a b")
        self.assertEqual(
            f.speech_text("![cat](a.jpg) **What** is {{this}}?"),
            "What is this?")

    def test_mc_option_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("lang?", "C#"), ("x", "C"), ("y", "apple"),
                 ("z", "banana"), ("w", "cherry")]]
        for seed in range(20):
            built = f.make_multiple_choice(
                pool[0], pool, rng=random.Random(seed))
            self.assertIn("C#", built["options"])

    def test_match_tile_is_the_card_answer(self):
        pool = [f.Card(question=q, answer=a) for q, a in
                [("calc?", "2*3"), ("x", "apple"),
                 ("y", "banana"), ("z", "cherry")]]
        board = f.match_board(pool, rng=random.Random(1))
        texts = [t["text"] for t in board["tiles"]]
        self.assertNotIn("2 3", texts)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.636 answer marks display tests OK",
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
            self.assertNotIn("v3.10.631 —", text)


if __name__ == "__main__":
    unittest.main()
