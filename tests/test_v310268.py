"""v3.10.384 markdown image renderer grammar."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_scanner(self):
        self.assertIn("function renderMarkdownImages(html)",JS)
    def test_desktop_reference(self):
        self.assertEqual(f.extract_images("![a](x(y(z)).png)"),[("a","x(y(z)).png")])
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
