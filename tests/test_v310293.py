"""v3.10.384 photo/draw editor."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_editor(self):
        js=pathlib.Path("mobile/app.js").read_text()
        html=pathlib.Path("mobile/index.html").read_text()
        for s in ["draw-open","photo-canvas","data-photo-mode","crop-apply","photo-side"]:
            self.assertIn(s,html)
        for s in ["bakePhoto","drawStrokes","photoSide"]:
            self.assertIn(s,js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
