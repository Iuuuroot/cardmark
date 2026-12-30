"""v3.10.383 reminder wording."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_wording(self):
        self.assertIn("開啟 App 時通知提醒",pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
