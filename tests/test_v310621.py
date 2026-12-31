"""v3.10.621: paste split reads ASCII arrows and a pipe.

apple -> 蘋果 / apple => 蘋果 / apple | 蘋果 were
skipped whole, although → / ⇒ / dash split the same
line.  Those spellings now split, phone and desktop;
table rows and separator-free lines are unchanged.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class PasteSeparatorTest(unittest.TestCase):
    def test_ascii_arrows_and_pipe_split(self):
        cards, skipped = f.text_to_cards(
            "apple -> 蘋果\nbanana => 香蕉\n"
            "cat|貓\ndog | 狗\nbird ｜ 鳥\nplain line")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果"), ("banana", "香蕉"),
             ("cat", "貓"), ("dog", "狗"),
             ("bird", "鳥")])
        self.assertEqual(skipped, 1)

    def test_unspaced_arrows_split(self):
        cards, skipped = f.text_to_cards(
            "apple->蘋果\nbanana=>香蕉")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果"), ("banana", "香蕉")])
        self.assertEqual(skipped, 0)

    def test_table_row_unchanged(self):
        cards, _ = f.text_to_cards(
            "| term | meaning |\n| --- | --- |\n"
            "| apple | 蘋果 |")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果")])

    def test_unicode_arrows_still_split(self):
        cards, _ = f.text_to_cards(
            "apple → 蘋果\nbanana ⇒ 香蕉")
        self.assertEqual(len(cards), 2)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.621 paste separator tests OK",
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
            self.assertNotIn("v3.10.616 —", text)


if __name__ == "__main__":
    unittest.main()
