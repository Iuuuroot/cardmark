"""v3.10.384 both-side photo edit."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_both(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("editingPhoto.front",js)
        self.assertIn("editingPhoto.back",js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
