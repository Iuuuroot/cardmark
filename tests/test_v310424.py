"""v3.10.424: timed exam in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ExamPlainWords(unittest.TestCase):
    def test_elapsed_label_plain_bilingual(self):
        label = flashdrill.exam_elapsed_label
        self.assertEqual(label(95), "1 分 35 秒")
        self.assertEqual(label(95, "en"), "1 min 35 sec")
        self.assertEqual(label(5), "5 秒")
        self.assertEqual(label(3725, "en"), "1 hr 2 min 5 sec")
        self.assertEqual(label("junk"), "0 秒")
        self.assertEqual(label(-3), "0 秒")
        # Compact report text stays for compatibility.
        cards = [flashdrill.Card("q", "a")]
        exam = flashdrill.ExamSession(cards, minutes=10,
                                      clock=lambda: 0.0)
        self.assertIn("elapsed_text", exam.report())

    def test_mobile_exit_settles_pending_answer(self):
        # Ending inside the feedback pause used to drop the
        # just-answered card ungraded; desktop flushes it.
        start = JS.index("function exitExam()")
        body = JS[start:start + 1400]
        self.assertIn("pendingExamAnswer.exam === exam", body)
        self.assertIn("recordMastered(card, ok ? 3 : 1)", body)
        self.assertIn("答過的照算，沒答的不計分", JS)
        self.assertIn("答過的照算，沒答的不計分", APP)

    def test_report_plain_score_time_and_overflow(self):
        for text in (JS, APP):
            self.assertIn("滿分 100", text)
            self.assertIn("out of 100", text)
            self.assertIn("重練會全部練到", text)
        self.assertIn("examElapsedLabel(report.elapsedSeconds", JS)
        self.assertIn("flashdrill.exam_elapsed_label(", APP)
        # Desktop all-correct says it once, not 0-missed too.
        self.assertIn('if report["missed_cards"]:', APP)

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
