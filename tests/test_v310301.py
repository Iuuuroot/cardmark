"""v3.10.383 column cap."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_huge_column(self):
        cards,w=f.parse_import_text("#guid column:100000000\nq\ta\n","tsv")
        self.assertEqual(len(cards),1)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
