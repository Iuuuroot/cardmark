"""v3.10.384 speech image grammar."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_scanner(self):
        self.assertIn("function imageSpans(text)",JS)
        self.assertIn("function stripImages(text)",JS)
    def test_desktop_reference(self):
        self.assertEqual(f.speech_text("![cat](a(1).png) what"),"what")
        self.assertEqual(f.speech_text("![cat](a b.png) what?"),"!cat what?")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
