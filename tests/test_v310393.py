"""v3.10.393: MC/exam/match flow check — desktop MC rhythm
matches mobile (900/1200ms), ending MC early settles the
answered card, plain words for match/exam progress."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310393(unittest.TestCase):
    def test_mc_rhythm_900_1200_both_platforms(self):
        self.assertEqual(f.mc_feedback_delay_ms(True), 900)
        self.assertEqual(f.mc_feedback_delay_ms(False), 1200)
        self.assertEqual(f.mc_feedback_delay_ms(True, True), 250)
        self.assertEqual(f.mc_feedback_delay_ms(False, True), 250)
        js = read("mobile", "app.js")
        self.assertIn("const MC_FEEDBACK_OK_MS = 900;", js)
        self.assertIn("const MC_FEEDBACK_WRONG_MS = 1200;", js)
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill.mc_feedback_delay_ms(", app)
        # The old fixed 950ms MC dwell is gone from _answer_mc.
        block = app.split("def _answer_mc", 1)[1].split(
            "def _flush_mc_pending", 1)[0]
        self.assertNotIn("950", block)
    def test_exit_mc_settles_answered_card(self):
        js = read("mobile", "app.js")
        self.assertIn("pendingMcAnswer", js)
        block = js.split("function exitMc()", 1)[1].split(
            "function finishExam", 1)[0]
        self.assertIn("pendingMcAnswer.token === sessionToken",
                      block)
        self.assertIn("grade(pending.ok ? 3 : 1", block)
        # Mode-tile re-tap uses the same exit paths (flush /
        # collect misses), not a bare restart.
        self.assertIn('if (practiceKind === "mc") '
                      '{ exitMc(); return; }', js)
        self.assertIn('if (practiceKind === "learn") '
                      '{ exitLearn(); return; }', js)
    def test_plain_words_match_exam_mc(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        for text in ("配錯 {x} 次", "答錯或沒作答",
                     "重練答錯和沒答的", "湊不出選項"):
            self.assertIn(text, js)
        for text in ("配錯 {mistakes} 次", "答錯或沒作答",
                     "重練答錯和沒答的", "湊不出選項"):
            self.assertIn(text, app)
        for text in (js, app):
            self.assertNotIn("失誤", text)
        # MC progress bar shows how many are correct so far.
        self.assertIn("已答對 {c}", js)
        self.assertIn("c: correct", js)
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))
if __name__ == "__main__":
    unittest.main()
