"""v3.10.383 both-side photo edit."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_both(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("editingPhoto.front",js)
        self.assertIn("editingPhoto.back",js)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
