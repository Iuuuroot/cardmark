"""v3.10.412: FSRS/review intervals in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class NextReviewLabel(unittest.TestCase):
    def test_plain_words_both_languages(self):
        label = flashdrill.next_review_label
        self.assertEqual(
            [label(d) for d in (1, 6, 29, 90, 365, 36500)],
            ["明天", "6 天後", "29 天後", "約 3 個月後",
             "約 1 年後", "約 100 年後"])
        self.assertEqual(
            [label(d, "en") for d in (1, 6, 60, 730)],
            ["tomorrow", "in 6 days", "in about 2 months",
             "in about 2 years"])
        # Junk heals to tomorrow, never crashes.
        self.assertEqual(label(None), "明天")
        self.assertEqual(label("junk"), "明天")

    def test_preview_never_mutates(self):
        rec = {"right": 5, "wrong": 0, "reps": 3, "interval": 16,
               "ease": 2.5, "due": "2026-12-31",
               "last": "2026-12-15"}
        snapshot = dict(rec)
        # v3.10.484: preview on the due day itself — a day
        # earlier is practising ahead and keeps the due day.
        from datetime import date
        due_day = date(2026, 12, 31)
        self.assertEqual(
            flashdrill.preview_interval(rec, 1, due_day), 1)
        self.assertGreater(
            flashdrill.preview_interval(rec, 4, due_day), 16)
        self.assertEqual(rec, snapshot)
        self.assertEqual(
            flashdrill.preview_interval({}, 4, algorithm="fsrs"), 14)

    def test_mobile_grade_preview_wired(self):
        self.assertIn("function nextReviewLabel", JS)
        self.assertIn("function previewInterval", JS)
        self.assertIn("nextReviewLabel, previewInterval", JS)
        self.assertIn('class="grade-when"', JS)
        self.assertIn('practiceKind === "normal" && !exam', JS)
        self.assertIn(".grade-when{", CSS)
        self.assertIn("下次複習 {when}", JS)
        self.assertIn("next review {when}", JS)

    def test_desktop_shows_next_review_and_plain_optimize(self):
        # The next_review string existed but was never shown.
        self.assertIn('"next_review"', APP)
        self.assertIn("flashdrill.next_review_label(", APP)
        self.assertIn("下次複習：{when}（{due}）", APP)
        # No interval-scale jargon left in optimize messages.
        self.assertNotIn("間隔倍率", JS)
        self.assertNotIn("間隔倍率", APP)
        self.assertIn("之後複習間隔會{dir}一點", JS)
        self.assertIn("之後複習間隔會{dir}一點", APP)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{flashdrill.__version__}"',
                      (ROOT / "flashdrill.py").read_text())
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f"cardmark-v{flashdrill.__version__}",
                      (ROOT / "mobile/sw.js").read_text())


if __name__ == "__main__":
    unittest.main()
