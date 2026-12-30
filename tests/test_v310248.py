"""v3.10.276: star/suspend disabled with no card."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class EmptyDeckBtnTests(unittest.TestCase):
    def test_disabled(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setDisabled($("star"), !card);', js)
        self.assertIn('setDisabled($("suspend"), !card);', js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.276")
if __name__ == "__main__":
    unittest.main()
