"""v3.10.384 import caps."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_caps(self):
        self.assertIn("IMPORT_MAX_CARDS = 10000",JS)
        self.assertGreaterEqual(JS.count("capImport(cards, warnings)"),2)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
