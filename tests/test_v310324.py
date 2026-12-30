"""v3.10.383 span fence."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_delete_first(self):
        text="Q: ```python\nprint(1)\n```\nA: outputs 1\n\nQ: second\nA: answer\n"
        cards,_=f.parse_text(text)
        out=f.delete_cards_from_text(text,[cards[0].id])
        self.assertIn("second",out)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
