"""v3.10.384 pathological markdown linearity."""
import pathlib, time, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_scanners(self):
        self.assertIn("function subMdLinks(text)",JS)
        self.assertIn("function renderMarkdownLinks(html, forPrint = false)",JS)
    def test_desktop_linear(self):
        t0=time.time();f.speech_text("![a]("*20000)
        self.assertLess(time.time()-t0,2)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
