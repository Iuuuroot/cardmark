"""v3.10.384 desktop auto EXIF/reload."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_src(self):
        s=pathlib.Path("flashdrill_app.py").read_text()
        self.assertIn("exif_transpose(im)",s)
        self.assertIn("load_paths([deck])",s)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
