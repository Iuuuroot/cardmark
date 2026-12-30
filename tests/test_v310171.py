"""v3.10.384: deck sheet reuses built list.

Open force-rebuilt rows + per-deck summaries even when
unchanged.  Memo tracks built/language; cross-tab force
still rebuilds.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckOpenTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('renderDecks("open")', js)
        self.assertIn("deckListMemo.built", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
