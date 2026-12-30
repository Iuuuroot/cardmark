"""v3.10.384 inert/label."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_src(self):
        self.assertIn('body > *',pathlib.Path("mobile/app.js").read_text())
        self.assertEqual(pathlib.Path("mobile/index.html").read_text().count('for="scheduler-retention"'),1)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
