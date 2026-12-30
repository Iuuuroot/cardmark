"""v3.10.384 edit empty/image path."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_dotdot(self):
        self.assertIsNone(f.resolve_image_path("/tmp/deck/deck.md","../secret.jpg"))
    def test_edit_guard(self):
        self.assertIn("editFront",pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
