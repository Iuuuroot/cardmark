"""v3.10.480: Match re-checked, a clean board is not refused.

One early card could block two later cards that pair cleanly
with each other (x/y first, then y/p and r/x): the board kept
the first card per tile text in deck order, reported one pair
and refused to start, although y/p + r/x is a clean board.
The phone also counted emoji as two characters toward the
80-character tile limit, so a 42-character question with 40
emoji sat out on the phone only.  And a stored match best of
0 — which backup merge writes for "never played" — was an
unbeatable 0:00.0 record on both sides.  Restarting on the
phone could also leave the old tiles on screen with no game
behind them, and stacked a Back-history entry every time.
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


class V310480Match(unittest.TestCase):
    def test_blocking_card_no_longer_refuses_board(self):
        cards = [f.Card("x", "y"), f.Card("y", "p"),
                 f.Card("r", "x")]
        for seed in range(6):
            board = f.match_board(cards, rng=random.Random(seed))
            self.assertEqual(board["pairs"], 2)
            texts = [t["text"] for t in board["tiles"]]
            self.assertEqual(len(set(texts)), len(texts))

    def test_duplicate_ids_count_once(self):
        cards = [f.Card("a", "1"), f.Card("a", "1"),
                 f.Card("b", "2"), f.Card("c", "3")]
        board = f.match_board(cards, rng=random.Random(0))
        self.assertEqual(board["pairs"], 3)
        tile_ids = [t["tile_id"] for t in board["tiles"]]
        self.assertEqual(len(set(tile_ids)), len(tile_ids))

    def test_zero_match_best_is_never_played(self):
        cleaned = app.clean_settings(
            {"match_best_6": 0, "match_best_4": 42.5,
             "blocks_best": 0})
        self.assertNotIn("match_best_6", cleaned)
        self.assertEqual(cleaned["match_best_4"], 42.5)
        self.assertEqual(cleaned["blocks_best"], 0)
        src = read("flashdrill_app.py")
        self.assertIn("previous <= 0", src)
        js = read("mobile", "app.js")
        self.assertIn('state[key] <= 0 : state[key] < 0', js)
        self.assertIn("previous === null ||", js)

    def test_restart_closes_and_does_not_stack_history(self):
        js = read("mobile", "app.js")
        start = js.index("function openMatch()")
        block = js[start:js.index("function closeMatch()",
                                   start)]
        self.assertIn("const wasOpen", block)
        self.assertIn("if (wasOpen) closeMatch();", block)
        self.assertIn("if (!wasOpen) pushOverlayHistory();",
                      block)

    def test_mobile_board_mirror_and_emoji_length(self):
        code = (
            "const m = require(%s);"
            "const mk = (q, a) => ({q, a, tags: []});"
            "const blocked = m.matchBoard("
            "  [mk('x','y'), mk('y','p'), mk('r','x')],"
            "  6, () => 0.5);"
            "const emoji = [0,1,2].map((i) =>"
            "  mk('q' + i + '\\u{1F600}'.repeat(40), 'a' + i));"
            "console.log(JSON.stringify([blocked.pairs,"
            "  m.matchBoard(emoji, 6, () => 0.5).pairs]));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [2, 3])

    def test_version_consistent(self):
        v = f.__version__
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
