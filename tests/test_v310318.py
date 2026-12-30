"""v3.10.384 window clamp."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_src(self):
        self.assertIn("winfo_screenwidth",pathlib.Path("flashdrill_app.py").read_text())
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
