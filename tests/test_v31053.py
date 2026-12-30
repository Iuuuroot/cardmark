"""v3.10.74: Learn flip vs MC options; mode exits."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ModeFixTests(unittest.TestCase):
    def test_learn_has_no_options_mc_does(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        learn = js.split('practiceKind === "learn") {',1)[1][:400]
        self.assertIn("setHidden(box, true)", learn)
        self.assertIn("makeMultipleChoice(card, state.cards)", js)
        self.assertIn("commitLearn(g >= 3)", js)
        app = (ROOT/"flashdrill_app.py").read_text(encoding="utf-8")
        self.assertIn("Learn is flip + self-grade, not MC", app)
    def test_exam_exit_everywhere(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        self.assertIn('id="exam-exit"', html)
        self.assertIn("function exitExam()", js)
        self.assertIn('["exam-exit", exitExam]', js)
        self.assertIn("popstate", js)
        app = (ROOT/"flashdrill_app.py").read_text(encoding="utf-8")
        self.assertIn("def _exit_exam", app)
        self.assertIn("btn_exam_exit", app)
    def test_game_safe_area(self):
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("env(safe-area-inset-top)", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
