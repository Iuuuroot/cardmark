"""v3.10.383 import caps."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_caps(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("capImport(parseDeck(text)",js)
        self.assertIn("capImport(textToCards",js)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
