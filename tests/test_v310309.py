"""v3.10.383 mobile optimizer."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_bounded(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("used.length",js)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
