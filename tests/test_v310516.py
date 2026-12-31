"""v3.10.516: Match re-checked, the same value is the
same tile.

Same-value tiles written another way ("2" / "2.0", "1e3" /
"1000", "50%" / "50 percent", date separators) shared a
board, so either answer looked right for either question;
a raw cloze span printed its syntax on the tile; the
6-pair best under matchBest06 counted for badges yet was
ignored at finish, and a text best dropped as junk.
"""
import json
import pathlib
import random
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def board(pairs):
    cards = [f.Card(q, a) for q, a in pairs]
    return f.match_board(cards, rng=random.Random(1))


class V310516Match(unittest.TestCase):
    def test_same_value_tiles_never_share_board(self):
        for pairs in (
                [("one", "2"), ("two", "2.0"),
                 ("three", "3"), ("four", "4")],
                [("one", "1000"), ("two", "1e3"),
                 ("three", "3"), ("four", "4")],
                [("one", "50%"), ("two", "50 percent"),
                 ("three", "3"), ("four", "4")],
                [("when", "2026/12/31"),
                 ("then", "2026-12-31"),
                 ("three", "3"), ("four", "4")],
                [("half", "1/2"), ("part", "½"),
                 ("three", "3"), ("four", "4")]):
            got = board(pairs)
            self.assertEqual(got["pairs"], 3, pairs)
            texts = [t["text"] for t in got["tiles"]]
            self.assertFalse(
                {pairs[0][1], pairs[1][1]} <= set(texts),
                pairs)
        # A card never pairs with its own same value.
        got = board([("2", "2.0"), ("three", "3"),
                     ("four", "4")])
        self.assertEqual(got["pairs"], 2)
        # Genuinely different values still share a board.
        got = board([("one", "2"), ("two", "3"),
                     ("three", "4")])
        self.assertEqual(got["pairs"], 3)

    def test_raw_cloze_tile_masks_and_answers(self):
        got = board([("Paris is in {{c1::France}}",
                      "France"),
                     ("three", "3"), ("four", "4")])
        texts = [t["text"] for t in got["tiles"]]
        self.assertIn("Paris is in [...]", texts)
        self.assertNotIn("c1::France", " ".join(texts))
        got = board([("capital", "{{c1::Paris::city}}"),
                     ("three", "3"), ("four", "4")])
        texts = [t["text"] for t in got["tiles"]]
        self.assertIn("Paris", texts)
        self.assertNotIn("c1::", " ".join(texts))

    def test_best_lookalike_key_and_text_value(self):
        self.assertEqual(
            f.canonical_settings(
                {"match_best_06": 25,
                 "match_best_6": 30})["match_best_6"], 25)
        self.assertEqual(
            f.canonical_settings(
                {"match_best_6": 30,
                 "match_best_06": 25})["match_best_6"], 25)
        cleaned = app.clean_settings(
            {"match_best_06": "２５"})
        self.assertEqual(cleaned["match_best_6"], 25.0)
        self.assertNotIn("match_best_06", cleaned)
        cleaned = app.clean_settings(
            {"match_best": {"matchBest06": 25,
                            "matchBest6": 30}})
        self.assertEqual(cleaned["match_best_6"], 25.0)
        # Bool / junk bests still drop.
        cleaned = app.clean_settings(
            {"match_best_6": True, "match_best_4": "junk"})
        self.assertNotIn("match_best_6", cleaned)
        self.assertNotIn("match_best_4", cleaned)

    def test_pairs_and_clock_heal(self):
        cards = [f.Card(f"q{i}", f"a{i}") for i in range(10)]
        for pairs, want in ((True, 6), ("６", 6),
                            (float("inf"), 6), (2.9, 2),
                            (-1, 0)):
            got = f.match_board(cards, pairs=pairs,
                                rng=random.Random(1))
            self.assertEqual(got["pairs"], want, pairs)
        game = f.MatchGame(cards[:2],
                           clock=lambda: float("inf"))
        self.assertEqual(game.report()["elapsed_seconds"],
                         0.0)

    def test_mobile_mirror(self):
        code = (
            "const m = require(__APP__);"
            "const mk = (q, a) => ({q, a, tags: []});"
            "const deck = [mk('one','2'), mk('two','2.0'),"
            "  mk('three','3'), mk('four','4')];"
            "const cloze = m.matchBoard("
            "  [mk('Paris is in {{c1::France}}','France'),"
            "   mk('three','3'), mk('four','4')],"
            "  6, () => 0.5);"
            "const many = Array.from({length: 10},"
            "  (_, i) => mk('q' + i, 'a' + i));"
            "const healed = m.healState({"
            "  cards: [mk('a','1')],"
            "  matchBest06: '２５', matchBest6: 30});"
            "console.log(JSON.stringify(["
            "  m.matchBoard(deck, 6, () => 0.5).pairs,"
            "  cloze.tiles.map((t) => t.text),"
            "  [true, '６', Infinity, 2.9].map((p) =>"
            "    m.matchBoard(many, p, () => 0.5).pairs),"
            "  healed.matchBest6,"
            "  'matchBest06' in healed,"
            "  m.canonicalSettings({match_best_06: 25,"
            "    match_best_6: 30}).match_best_6,"
            "  m.createMatchGame(many.slice(0, 2), 6,"
            "    () => 0.5, () => Infinity)"
            "    .report().elapsedSeconds]));"
        ).replace("__APP__",
                  json.dumps(str(ROOT / "mobile" / "app.js")))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(got[0], 3)
        self.assertIn("Paris is in [...]", got[1])
        self.assertNotIn("c1::", " ".join(got[1]))
        self.assertEqual(got[2], [6, 6, 6, 2])
        self.assertEqual(got[3], 25)
        self.assertFalse(got[4])
        self.assertEqual(got[5], 25)
        self.assertEqual(got[6], 0)

    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^\d+\.\d+\.\d+$")
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
