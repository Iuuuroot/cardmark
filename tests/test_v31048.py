"""v3.10.74: switch rebound + title entrance."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
class MotionTests(unittest.TestCase):
    def test_motion(self):
        css=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("@keyframes title-in",css)
        self.assertIn(".plan-switch::after{transition:transform .34s var(--ease-spring)}",css)
        self.assertIn("prefers-reduced-motion:reduce){.masthead h1",css)
    def test_version(self): self.assertEqual(f.__version__,"3.10.249")
if __name__=="__main__": unittest.main()
