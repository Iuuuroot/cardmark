"""v3.10.384 MC/Learn entry performance."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_bounded(self):
        self.assertIn("const offer = (list, clean, diff, tie)",JS)
        self.assertIn('negWrong: -recordCount(rec, "wrong")',JS)
        self.assertIn("Self-replacing getters",JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
