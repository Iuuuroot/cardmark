"""v3.10.384 blur/clamp."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
CSS=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_css(self):
        self.assertIn(".sheet-card{backdrop-filter:none",CSS)
        self.assertIn("clamp(24px,8vw,34px)",CSS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
