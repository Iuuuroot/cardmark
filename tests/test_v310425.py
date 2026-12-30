"""v3.10.425: Match game in plain words."""
import pathlib
import random
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


def _game():
    cards = [flashdrill.Card("apple", "蘋果"),
             flashdrill.Card("cat", "貓"),
             flashdrill.Card("dog", "狗")]
    return flashdrill.MatchGame(cards, pairs=3,
                                rng=random.Random(7),
                                clock=lambda: 0.0)


class MatchPlainWords(unittest.TestCase):
    def test_same_kind_moves_pick_not_mistake(self):
        game = _game()
        c0, c1 = game.cards[0], game.cards[1]
        self.assertEqual(game.pick(c0.id + ":q")["result"],
                         "selected")
        event = game.pick(c1.id + ":q")
        self.assertEqual(event["result"], "same_kind")
        self.assertEqual(game.mistakes, 0)
        self.assertEqual(game.attempts, 0)
        self.assertEqual(game.selected, c1.id + ":q")
        # The moved pick can still complete its pair, and a
        # genuine wrong pair still counts.
        self.assertEqual(game.pick(c1.id + ":a")["result"],
                         "matched")
        game.pick(c0.id + ":q")
        other = [c for c in game.cards
                 if c.id not in (c0.id, c1.id)][0]
        self.assertEqual(game.pick(other.id + ":a")["result"],
                         "wrong")
        self.assertEqual(game.mistakes, 1)

    def test_too_few_says_count_and_next_step(self):
        for text in (JS, APP):
            self.assertIn("能配對的只有", text)
            self.assertIn("先新增幾張短卡，再來玩配對", text)
            self.assertIn("Add a few short cards, then play Match",
                          text)
            self.assertIn("一張題目配一張答案", text)
            self.assertIn("pair one question with one answer",
                          text.lower())
        self.assertIn('pairs=game.pairs', APP)

    def test_finish_time_plain_words(self):
        self.assertIn(
            "examElapsedLabel(report.elapsedSeconds", JS)
        self.assertIn("flashdrill.exam_elapsed_label(", APP)
        # Best time keeps tenths (it is a record to beat).
        self.assertIn("formatClockTenths(best)", JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)
