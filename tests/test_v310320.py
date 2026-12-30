"""v3.10.383 README modes."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_readme(self):
        r=pathlib.Path("README.md").read_text()
        self.assertIn("Four focused modes",r)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
