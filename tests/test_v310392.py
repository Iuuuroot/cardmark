"""v3.10.392: Learn flip/self-grade plain words, desktop Learn
buttons usable + single-card start, early exit collects misses."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310392(unittest.TestCase):
    def test_missed_cards_reported_for_early_exit(self):
        cards = [f.Card("q1", "a1"), f.Card("q2", "a2")]
        s = f.LearnSession(cards)
        s.answer(False)   # q1 missed, unmastered
        s.answer(True)    # q2 level 1
        s.answer(True)    # q1 level 1 (still unmastered, missed)
        report = s.report()
        self.assertEqual([c.question for c in
                          report["missed_cards"]], ["q1"])
        # Mastered after a miss is recorded at mastery, not exit.
        s.answer(True)    # q2 mastered
        s.answer(True)    # q1 mastered
        self.assertEqual(s.report()["missed_cards"], [])
    def test_plain_grade_labels_both_platforms(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        for text in ("1 不會", "2 有點難", "3 記得", "4 很熟",
                     "1 Forgot", "2 Shaky", "3 Got it"):
            self.assertIn(text, js)
            self.assertIn(text, app)
        for text in (js, app):
            self.assertNotIn("1 再來一次", text)
            self.assertNotIn("3 良好", text)
        self.assertIn("答錯的 {n} 張已收進錯題本", js)
        self.assertIn("missedCards", js)
        self.assertIn("recordMastered(card, 1)", js)
    def test_desktop_learn_flip_buttons_not_disabled(self):
        app = read("flashdrill_app.py")
        # Learn branch disables only hint/next now.
        learn_block = app.split(
            'if self.practice_kind == "learn":\n'
            '                # v3.10.392', 1)[1][:400]
        self.assertIn('self.btn_hint.configure(state="disabled")',
                      learn_block)
        self.assertNotIn("btn_reveal", learn_block)
        self.assertNotIn("grade_buttons", learn_block)
        # Single-card Learn can start (no distractor gate).
        self.assertNotIn(
            'len(question.get("options") or []) < 2', app)
        # Early exit records missed cards.
        self.assertIn('"missed_cards", []', app)
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))
if __name__ == "__main__":
    unittest.main()
