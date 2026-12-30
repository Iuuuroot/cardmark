"""v3.10.276 safeFileName hardening."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_reserved(self):
        self.assertIn("con|prn|aux|nul|com[1-9]|lpt[1-9]",JS)
    def test_version(self): self.assertEqual(f.__version__,"3.10.276")
if __name__=="__main__": unittest.main()
