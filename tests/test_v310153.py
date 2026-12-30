"""v3.10.384: deck-write hash escaping is Unicode.

deckFieldLines escaped #tags with [^\\W_], ASCII-only in JS:
a question "蘋果 #水果" (no tags) was written unescaped and
desktop re-read it as question 蘋果 + tag 水果. The lookahead
is now [\\p{L}\\p{N}], mirroring desktop _ESCAPE_HASH_RE;
round-trip verified both ends.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckEscapeTests(unittest.TestCase):
    def test_desktop_reference(self):
        cards, _ = f.parse_text("Q: 蘋果 \\#水果\nA: apple\n")
        self.assertEqual(cards[0].question, "蘋果 #水果")
        self.assertEqual(cards[0].tags, [])
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn(r"(?<!\S)#(?=[\p{L}\p{N}])", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
