"""v3.10.74: FLIP layout + easing tokens."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
class FlipTests(unittest.TestCase):
    def test_flip(self):
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function flipReorder",js)
        self.assertIn('flipReorder(list, ".deck-item"',js)
        self.assertIn("reduceMotion()",js)
        css=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
        for tok in ("--ease-fluid","--ease-spring","--ease-out"):
            self.assertIn(tok,css)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
