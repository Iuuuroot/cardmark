"""v3.10.74: theme morph."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ThemeMorphTests(unittest.TestCase):
    def test_morph(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("theme-morph", js)
        self.assertIn(".theme-morph .svg-icon", css)
        self.assertIn('aria-pressed="true"] .theme-sun', css)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.134")
if __name__ == "__main__":
    unittest.main()
