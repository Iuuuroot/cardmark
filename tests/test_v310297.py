"""v3.10.384 stats scope label."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_label(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("目前範圍共",js); self.assertNotIn("全部牌組共 {total}",js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
