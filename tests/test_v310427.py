"""v3.10.427: Learn mode in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class LearnPlainWords(unittest.TestCase):
    def test_progress_halfway_credit(self):
        deck = [flashdrill.Card("q0", "a0"),
                flashdrill.Card("q1", "a1")]
        session = flashdrill.LearnSession(deck, pool=deck)
        self.assertEqual(session.progress, 0.0)
        session.answer(True)  # q0 level 1 of 2
        self.assertEqual(session.progress, 0.25)
        session.answer(False)  # q1 wrong, back to level 0
        self.assertEqual(session.progress, 0.25)
        self.assertEqual(
            [c.question for c in
             session.report()["missed_cards"]], ["q1"])
        # Mobile mirror counts the same halfway credit.
        self.assertIn("Math.min(s.level, session.target)",
                      JS)

    def test_exit_settles_pending_self_grade(self):
        # Mobile defers the self-grade commit behind the exit
        # transition; exitLearn must flush it first (desktop
        # commits at once), like MC/exam exits.
        self.assertIn("pendingLearnAnswer", JS)
        self.assertIn("pendingLearnAnswer = { card, ok: g >= 3",
                      JS)
        exit_body = JS.split("function exitLearn()")[1] \
            .split("function exitMc()")[0]
        self.assertIn("commitLearn(pendingLearnAnswer.ok)",
                      exit_body)
        self.assertIn(
            'if (practiceKind !== "learn" || !learn) return;',
            exit_body)
        # Missed-card recording still runs after the flush.
        self.assertLess(
            exit_body.index("commitLearn(pendingLearnAnswer.ok)"),
            exit_body.index("missedCards"))

    def test_plain_words_both_platforms(self):
        for text in (JS, APP):
            self.assertIn("答對 {target} 次就學會", text)
            self.assertNotIn("Lv.{level}/{target}", text)
            # v3.10.483: photo sides learn too, so the note
            # says words or a photo.
            self.assertIn("題目和答案都要有文字或照片", text)
            self.assertNotIn("照片卡先補上文字意思", text)
            self.assertNotIn("牌組卡片太少，無法開始學習模式",
                             text)
            self.assertIn("both need words or a photo", text)
        self.assertIn("先想題目，翻面對答案", JS)
        self.assertNotIn("答案（選出題目）", JS)
        self.assertIn("see the answer, think of the question",
                      APP)
        # Finish line says the time in plain words.
        self.assertIn(
            "examElapsedLabel(report.elapsedSeconds, state.lang)",
            JS)
        self.assertIn("flashdrill.exam_elapsed_label(", APP)
        learn_done = APP.split('"learn_done", mastered=')[1][:300]
        self.assertIn("exam_elapsed_label", learn_done)
        self.assertNotIn("elapsed_text", learn_done)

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
