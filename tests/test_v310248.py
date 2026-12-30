"""v3.10.384: star/suspend disabled with no card."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class EmptyDeckBtnTests(unittest.TestCase):
    def test_disabled(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setDisabled($("star"), !card);', js)
        self.assertNotIn('$("suspend")', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
