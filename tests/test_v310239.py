"""v3.10.249: theme switching keeps transform transitions."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ThemeTransformTests(unittest.TestCase):
    def test_transform_restored(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("html.theme-switching [id$=\"-sheet\"] .sheet-card", css)
        self.assertIn("transition:transform var(--motion-close)", css)
        self.assertIn("html.theme-switching button", css)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.249")
if __name__ == "__main__":
    unittest.main()
