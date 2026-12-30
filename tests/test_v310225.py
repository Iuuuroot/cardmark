"""v3.10.249: escape fast path."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class EscapeFastPathTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("if (!/[&<>\"']/.test(s)) return s;", js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.249")
if __name__ == "__main__":
    unittest.main()
