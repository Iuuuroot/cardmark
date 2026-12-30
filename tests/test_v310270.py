"""v3.10.384 safeFileName hardening."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_reserved(self):
        self.assertIn(# v3.10.503: superscript reserved names too.
        "con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]",JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
