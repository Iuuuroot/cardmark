"""v3.10.276 UI paint layer."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
CSS=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_layer(self):
        self.assertIn("-webkit-text-size-adjust:100%",CSS)
        self.assertIn("font-optical-sizing:auto",CSS)
        self.assertIn("::selection{",CSS)
    def test_version(self): self.assertEqual(f.__version__,"3.10.276")
if __name__=="__main__": unittest.main()
