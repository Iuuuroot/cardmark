"""v3.10.384: grade haptic fires at the tap.

MC answers vibrate immediately; a direct grade waited for
the 200ms exit to commit before haptic() ran, detached
from the press, and Learn self-grade never vibrated at all
(its branch returns before the haptic line). grade() now
fires at tap time in the exit branch and silences the
commit; the Learn direct path fires too.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class GradeHapticTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function grade(g, opts)")
        seg = js[i:i + 3400]  # v3.10.427 pending-learn block
        # tap-time haptic precedes transitionAdvance
        self.assertLess(seg.index("haptic(gradeHapticKind(g))"),
                        seg.index("transitionAdvance(() => {"))
        self.assertIn("silentHaptic: true", seg)
        # learn branch fires as well
        # v3.10.427: first learn mention is the pending-answer
        # record; the self-grade branch is the second one.
        j = seg.index('practiceKind === "learn" && learn) {',
                      seg.index("transitionAdvance"))
        self.assertIn("haptic(gradeHapticKind(g))", seg[j:j + 300])
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
