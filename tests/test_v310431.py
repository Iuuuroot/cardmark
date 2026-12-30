"""v3.10.431: statistics in plain words."""
import pathlib
import unittest
from datetime import date

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
TODAY = date(2026, 12, 31)


class StatisticsPlainWords(unittest.TestCase):
    def test_accuracy_percent_never_lies_at_edges(self):
        # 199/200 rounded to a clean-sweep 100%; 1/1000 to 0%.
        self.assertEqual(flashdrill.accuracy_percent(199, 1), 99)
        self.assertEqual(flashdrill.accuracy_percent(1, 999), 1)
        self.assertEqual(flashdrill.accuracy_percent(5, 0), 100)
        self.assertEqual(flashdrill.accuracy_percent(0, 5), 0)
        # No answers: dash, not a misleading 0%.
        self.assertIsNone(flashdrill.accuracy_percent(0, 0))
        self.assertEqual(flashdrill.accuracy_percent(3, 1), 75)

    def test_answers_without_daily_are_history(self):
        # Imported/restored progress can carry right/wrong
        # with no daily entries; the empty state hid it.
        card = flashdrill.Card("q", "a")
        data = flashdrill.statistics_page_data(
            [card], {card.id: {"right": 3, "wrong": 1}}, {},
            today=TODAY)
        self.assertTrue(data["has_history"])
        self.assertEqual(data["accuracy_percent"], 75)
        empty = flashdrill.statistics_page_data(
            [card], {}, {}, today=TODAY)
        self.assertFalse(empty["has_history"])
        self.assertIsNone(empty["accuracy_percent"])

    def test_future_daily_not_counted_yet(self):
        card = flashdrill.Card("q", "a")
        data = flashdrill.statistics_page_data(
            [card], {}, {"2999-01-01": {"reviewed": 9},
                         "2026-12-31": {"reviewed": 2}},
            today=TODAY)
        self.assertEqual(data["total_reviewed"], 2)

    def test_plain_words_both_platforms(self):
        self.assertIn("function accuracyPercent", JS)
        self.assertIn("data.hasHistory", JS)
        self.assertIn('data["has_history"]', APP)
        self.assertIn('data["accuracy_percent"]', APP)
        # Streak detail explains itself in plain words.
        for text in ("今天還沒複習，複習一張就延續到今天",
                     "連續天數算到今天",
                     "one card keeps the streak going"):
            self.assertIn(text, JS)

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


if __name__ == "__main__":
    unittest.main()
