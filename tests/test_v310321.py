"""v3.10.384 occ not cloze."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_occ(self):
        cards,_=f.parse_import_text("![x](a.jpg) {{occ:10,10,20,20}}\ty\n","tsv")
        self.assertEqual(cards[0].answer,"y"); self.assertFalse(cards[0].cloze)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
