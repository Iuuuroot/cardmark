"""v3.10.249: palette selection in place."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class PaletteSelectionTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function syncPaletteSelection", js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.249")
if __name__ == "__main__":
    unittest.main()
