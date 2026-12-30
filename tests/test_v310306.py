"""v3.10.384 cloze text import."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_cloze(self):
        cards,_=f.parse_import_text("Capital {{c1::Paris}}\t\n","tsv")
        self.assertEqual(len(cards),1); self.assertTrue(cards[0].cloze)
        cards,_=f.parse_import_text("Capital {{c1::Paris}}\tnote\n","tsv")
        self.assertEqual(cards[0].hint,"note")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
