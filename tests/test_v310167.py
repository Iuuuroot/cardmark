"""v3.10.384: deck memo signature includes suspended.

Suspending a card with an existing record changed no
aggregate in renderDecks' signature, so the header due
count stayed stale.  The loop now counts suspended and
reads favorite via cleanBool; deck-cover writes guarded.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckSigTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("statsSuspended", js)
        self.assertIn("coverEl.dataset.glyph", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
