"""v3.10.384 span fence."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_delete_first(self):
        text="Q: ```python\nprint(1)\n```\nA: outputs 1\n\nQ: second\nA: answer\n"
        cards,_=f.parse_text(text)
        out=f.delete_cards_from_text(text,[cards[0].id])
        self.assertIn("second",out)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
