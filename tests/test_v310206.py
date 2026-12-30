"""v3.10.276: blocks/sprint tick writes guarded."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class GameTickTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setText($("blocks-submit")', js)
        self.assertIn('setText($("sprint-submit")', js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.276")
if __name__ == "__main__":
    unittest.main()
