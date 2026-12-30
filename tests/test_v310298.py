"""v3.10.384 touch undo."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_button(self):
        self.assertIn("undo-grade",pathlib.Path("mobile/index.html").read_text())
        self.assertIn('$("undo-grade").addEventListener',pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
