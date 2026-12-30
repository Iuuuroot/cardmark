"""v3.9.1 More-menu icon clipping regression."""
import pathlib, unittest
import flashdrill as _fd
_V = _fd.__version__
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*parts): return ROOT.joinpath(*parts).read_text(encoding="utf-8")
class MoreIconClippingTests(unittest.TestCase):
    def test_mobile_row_and_chip(self):
        css = read("mobile/style.css")
        self.assertIn("--icon-chip:36px", css)
        self.assertIn(".more-row{min-height:66px;padding:12px", css)
        self.assertIn("flex:0 0 var(--icon-chip)", css)
    def test_desktop_row_height(self):
        self.assertIn("MORE_ROW_H = 52", read("flashdrill_app.py"))
    def test_version_and_changelog(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn("## [3.9.1]", read("CHANGELOG.md"))
if __name__ == "__main__":
    unittest.main()
