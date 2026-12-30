"""v3.10.383 mobile cloze export."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_restore(self):
        self.assertIn("function restoreCloze",JS)
        self.assertIn("restoreCloze(c.q, c.a)",JS)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
