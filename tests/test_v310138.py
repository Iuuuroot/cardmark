"""v3.10.384: toast size morphs when the message changes.

#toast is width:max-content with no width transition, so
re-toasting while visible (import progress) snapped the
pill's width and centred position on every update — the
style.css comment claimed a toast width morph that was
never implemented. toast() now WAAPI-morphs width/height
240ms when already showing; reduced motion swaps instantly.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ToastMorphTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        # v3.10.449: toast() queues behind button toasts;
        # the morph lives in showToastNow.
        # v3.10.497: showToastNow gained a kind argument.
        # v3.10.499: repeat-toast re-announce grew the head.
        i = js.index("function showToastNow(msg, actionLabel, actionFn, holdMs,")
        seg = js[i:i + 3200]
        self.assertIn("wasShowing", seg)
        self.assertIn("el.animate([", seg)
        self.assertIn("duration: 240", seg)
        self.assertIn("!reduceMotion()", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
