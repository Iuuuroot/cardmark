"""v3.10.384 README modes."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_readme(self):
        r=pathlib.Path("README.md").read_text()
        self.assertIn("Four focused modes",r)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
