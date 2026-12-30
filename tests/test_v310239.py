"""v3.10.384: theme switching keeps transform transitions."""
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
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
