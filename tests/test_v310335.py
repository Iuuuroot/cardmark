"""v3.10.384 cloze mask import."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_mask(self):
        cards,_=f.parse_import_text("Capital {{c1::Paris}}\tFrance\n","tsv")
        self.assertEqual(cards[0].question,"Capital [...]")
        self.assertEqual(cards[0].answer,"Paris")
        self.assertTrue(cards[0].cloze)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
