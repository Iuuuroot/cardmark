"""v3.10.383 fence marker."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_fence(self):
        cards,_=f.parse_text("Q: ```python\nprint(1)\n```\nA: outputs 1\n")
        self.assertEqual(len(cards),1)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
