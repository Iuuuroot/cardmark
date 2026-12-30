"""v3.10.384 desktop deck list scrolls, missing paths filtered."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_no_14_cap(self):
        src = pathlib.Path("flashdrill_app.py").read_text()
        self.assertNotIn("in ordered[:14]:", src)
        self.assertIn("if Path(p).exists()][:60]", src)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
