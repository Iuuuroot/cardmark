"""v3.10.384 fence writer/span."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_roundtrip(self):
        cards=[f.Card("q","```python\ncode\n```"),f.Card("q2","a2")]
        out=f.cards_to_deck_text(cards)
        back,_=f.parse_text(out)
        self.assertEqual(len(back),2)
    def test_delete_a_fence(self):
        text="Q: q1\nA: ```python\ncode\n```\n\nQ: q2\nA: a2\n"
        cards,_=f.parse_text(text)
        self.assertIn("q2",f.delete_cards_from_text(text,[cards[0].id]))
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
