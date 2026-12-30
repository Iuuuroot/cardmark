"""v3.10.384 cloze columns."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_columns(self):
        cards,_=f.parse_import_text("#separator:tab\n#columns:Text\tBack Extra\nThe capital is {{c1::Paris}}.\tFrance\n","tsv")
        self.assertEqual(len(cards),1); self.assertEqual(cards[0].hint,"France")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
