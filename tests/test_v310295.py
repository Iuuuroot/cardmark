"""v3.10.384 import caps."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_caps(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("capImport(parseDeck(text)",js)
        self.assertIn("capImport(preview.cards",js)  # v410 preview state
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
