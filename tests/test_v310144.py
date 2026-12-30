"""v3.10.384: hover feedback only where hover exists.

Design-resources sweep (Emil design engineering, native):
the mobile CSS had essentially no :hover states, so the
desktop PWA felt dead under a mouse, while naive :hover
would stick after taps on touch. A (hover:hover) and
(pointer:fine) block now tints pills/rows/tiles/options
with a color-mix whisper; answered MC options and disabled
controls keep state colours. Zero dependencies.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class HoverFeedbackTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("@media (hover:hover) and (pointer:fine)", css)
        self.assertIn(".mc-option:not(.right):not(.wrong):hover", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
