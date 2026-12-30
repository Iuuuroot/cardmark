"""v3.10.384 cloze colon."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_desktop(self):
        cards,_=f.parse_import_text("Time {{c1::12:30}}\t\n","tsv")
        self.assertEqual(cards[0].answer,"12:30")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
