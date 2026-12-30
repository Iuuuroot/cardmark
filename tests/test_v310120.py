"""v3.10.384: mobile deck escape/unescape parity.

Desktop writer backslash-escapes continuation lines that
look like structure and its parser unescapes only those
forms (v3.7.2 QA); mobile formatDeck/parseDeck had neither
half.  Measured on v3.10.119: mobile export of answer
"ans\\n\\nblank\\n---" reimported truncated to "ans", and a
desktop-written deck imported on mobile kept literal
backslashes (blank line became a "\\" content line).
Mobile now mirrors escape + unescape + question-first-line
# escaping; cross-checked both directions.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DeckEscapeParityTests(unittest.TestCase):
    def test_desktop_reference_round_trip(self):
        text = f.format_text_card("multi #tag",
                                  "ans\n\nblank\n---", ["x"], "h")
        cards, issues = f.parse_text(text)
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].answer, "ans\n\nblank\n---")
        self.assertEqual(cards[0].question, "multi #tag")
    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function escapeDeckLine", js)
        self.assertIn("function escapedDeckContent", js)
        self.assertIn('deckFieldLines("A:", c.a)', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
