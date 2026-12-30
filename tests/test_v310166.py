"""v3.10.384: cleanDecks identity memo.

The backup-restore chain re-cleaned an already-healed decks
array four more times (parse -> merge -> apply -> plan),
each a full card copy at 20,000 cards.  A decks array
cleanDecks itself produced now returns as-is; the deck-level
shape check keeps healState's legacy rescue (push an id-less
deck, re-clean for the id) working.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class CleanDecksMemoTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("_cleanDecksMemo", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
