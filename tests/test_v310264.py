"""v3.10.383 blur/clamp."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
CSS=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_css(self):
        self.assertIn(".sheet-card{backdrop-filter:none",CSS)
        self.assertIn("clamp(24px,8vw,34px)",CSS)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
