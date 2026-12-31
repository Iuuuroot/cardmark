"""v3.10.631: Match symbol tiles play, twins stay apart.

Multiple choice learned in v3.10.630 that != and the
not-equal sign are the same option, but Match keyed only
tiles starting with a digit: a not-equal / infinity tile
normalised to nothing and sat out, a root tile keyed as
its radicand, and pi beside typed pi shared one board.
Every tile now keys through mc_equiv_key first.
"""
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class MatchSymbolTileTest(unittest.TestCase):
    def test_typed_and_symbol_share_tile_key(self):
        for symbol, typed in [
                ("≠", "!="), ("≤", "<="), ("≥", ">="),
                ("→", "->"), ("←", "<-"), ("⇒", "=>"),
                ("π", "pi"), ("∞", "inf"), ("√9", "sqrt(9)"),
                ("√9", "sqrt9"), ("±5", "+-5"),
                ("≈3", "~=3"), ("≮", "!<"), ("a≠b", "a != b"),
                ("a→b", "a->b")]:
            self.assertTrue(f._match_tile_key(symbol), symbol)
            self.assertEqual(f._match_tile_key(symbol),
                             f._match_tile_key(typed), typed)

    def test_root_is_not_its_radicand(self):
        self.assertNotEqual(f._match_tile_key("√9"),
                            f._match_tile_key("9"))

    def test_direction_and_negation_stay_distinct(self):
        self.assertNotEqual(f._match_tile_key("→"),
                            f._match_tile_key("←"))
        self.assertNotEqual(f._match_tile_key("≠"),
                            f._match_tile_key("≤"))
        self.assertNotEqual(f._match_tile_key("≮"),
                            f._match_tile_key("<"))

    def test_plain_words_unchanged(self):
        self.assertEqual(f._match_tile_key("Paris"), "paris")
        self.assertEqual(f._match_tile_key("pine"), "pine")
        self.assertEqual(f._match_tile_key("info"), "info")
        self.assertEqual(f._match_tile_key("sqrt"), "sqrt")

    def test_symbol_card_plays_twin_stays_off(self):
        cards = [f.Card(q, a) for q, a in [
            ("not equal?", "≠"), ("typed?", "!="),
            ("x", "apple"), ("y", "banana"),
            ("z", "cherry")]]
        seen_symbol = False
        for seed in range(20):
            board = f.match_board(
                cards, pairs=5, rng=random.Random(seed))
            texts = [t["text"] for t in board["tiles"]]
            self.assertFalse(
                "≠" in texts and "!=" in texts, texts)
            seen_symbol = seen_symbol or "≠" in texts
        self.assertTrue(seen_symbol)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.631 match symbol tests OK",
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
            self.assertNotIn("v3.10.626 —", text)


if __name__ == "__main__":
    unittest.main()
