"""v3.10.384: match-tile selected ring, no layout shift.

.selected raised border-width 1px -> 2px, shrinking the
content box and reflowing tile text mid-scale. The ring is
now an inset box-shadow; forced-colors keeps a real border.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MatchRingTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        i = css.rindex(".match-tile.selected{border-width:1px")
        seg = css[i:i + 400]
        self.assertIn("inset 0 0 0 1px var(--accent)", seg)
        self.assertIn("forced-colors", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
