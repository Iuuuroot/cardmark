"""v3.10.384 apkg caps."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
PY=(ROOT/"flashdrill.py").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_caps(self):
        self.assertIn("512 * 1024 * 1024",PY)
        self.assertIn("LIMIT ?",PY)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
