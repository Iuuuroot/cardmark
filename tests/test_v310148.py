"""v3.10.384: current-deck ring without layout shift.

.deck-item.current raised border-width to 2px, shrinking
the row content box and nudging labels on deck switch.
Inset shadow ring instead; forced-colors keeps a border.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckRingTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        i = css.rindex(".deck-item.current{border-width:1px")
        self.assertIn("inset 0 0 0 1px var(--accent)", css[i:i+300])
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
