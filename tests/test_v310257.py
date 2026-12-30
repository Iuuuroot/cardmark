"""v3.10.384 bulk feedback."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_toasts(self):
        self.assertGreaterEqual(JS.count('toast(t("selectFirst"))'),3)
        self.assertIn('selectFirst: "先勾選卡片"',JS)
        self.assertIn('selectFirst: "Select cards first"',JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
