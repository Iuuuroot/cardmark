"""v3.10.74: motion system reduced-motion coverage."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
class MotionCoverageTests(unittest.TestCase):
    def test_all_new_motion_has_fallback(self):
        css=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
        for sel in (".nf-strip",".masthead h1",".plan-switch::after"):
            self.assertIn(sel,css)
        self.assertGreaterEqual(css.count("prefers-reduced-motion"),5)
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("reduceMotion()",js)  # rollNumber + flipReorder
        self.assertGreaterEqual(js.count("reduceMotion()"),2)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
