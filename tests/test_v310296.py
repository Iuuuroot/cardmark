"""v3.10.383 external links."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_target(self):
        self.assertIn('target="_blank"',pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
