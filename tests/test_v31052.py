"""v3.10.74: command palette."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class PaletteTests(unittest.TestCase):
    def test_pure_helpers_exported(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function paletteFilter", js)
        self.assertIn("function paletteNavIndex", js)
        self.assertIn("paletteFilter, paletteNavIndex", js)
    def test_shortcut_and_aria(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        self.assertIn('["palette", "Ctrl+K"]', js)
        self.assertIn('k: "palette"', js)
        self.assertIn('id="palette-sheet"', html)
        self.assertIn('role="listbox"', html)
        self.assertIn('role="combobox"', html)
        # v3.10.591: no empty activedescendant in the
        # markup; JS sets/removes it as rows activate.
        self.assertIn('aria-autocomplete="list"', html)
        self.assertIn("aria-activedescendant", js)
        self.assertIn('id="palette-open"', html)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
