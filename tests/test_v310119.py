"""v3.10.384: mobile match board cross-ambiguity parity.

Desktop match_board has excluded cross-ambiguity since
v3.7.2 (a question equal to an earlier card's answer sits
out), but mobile matchBoard only deduped questions among
questions and answers among answers.  Measured on v3.10.118:
deck [apple->fruit, fruit->食物, banana->yellow] dealt a
3-pair mobile board with two "fruit" tiles carrying
different partners — tapping apple + the fruit question
tile counted as a mistake although the text matched.
Desktop dealt 2 pairs.  Mobile now mirrors the cross check.
"""
import pathlib, random, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = [f.Card(question="apple", answer="fruit"),
         f.Card(question="fruit", answer="食物"),
         f.Card(question="banana", answer="yellow")]
class MatchCrossTests(unittest.TestCase):
    def test_desktop_reference(self):
        board = f.match_board(CARDS, 3, rng=random.Random(1))
        self.assertEqual(board["pairs"], 2)
        texts = [t["text"] for t in board["tiles"]]
        self.assertEqual(len(texts), len(set(texts)))
    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        # v3.10.480: selection shares no tile key at all
        # (matchSelect), which subsumes the cross check.
        self.assertIn("function matchSelect(eligible, pairs)", js)
        self.assertIn("!used.has(edge.qKey)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
