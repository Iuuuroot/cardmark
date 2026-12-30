"""v3.10.384: MC feedback grows in, no layout jump.

fb.hidden=false pushed everything below the feedback line
down in one frame; feedback-rise only moved the text.
answerMc now WAAPI-morphs the line's height 0 -> natural
over 300ms (overflow hidden during, restored after).
Reduced motion instant.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class McFeedbackMorphTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function answerMc(i)")
        # v3.10.481: slice to the next function, not a fixed
        # length the exam time-up check outgrew.
        seg = js[i:js.index("function snapshotMastered", i)]
        self.assertIn("fb.animate([", seg)
        self.assertIn('{ height: "0px", opacity: 0 }', seg)
        self.assertIn('fb.style.overflow = ""', seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
