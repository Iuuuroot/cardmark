"""v3.10.384 normalizeQuestion parity."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_strip(self):
        self.assertIn("stripOcclusions(stripImages(String(text",JS)
    def test_desktop_reference(self):
        self.assertEqual(f.normalize_question("{{occ:10,10,20,20:lab}} img"),"img")
        self.assertEqual(f.normalize_question("![cat](a(1).png) what"),"what")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
