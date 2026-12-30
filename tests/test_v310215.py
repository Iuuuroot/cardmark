"""v3.10.383: session bar hidden guarded."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SessionBarTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setHidden($("learn-bar"), false)', js)
        self.assertIn('setHidden($("empty"), !!card || finished)', js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__":
    unittest.main()
