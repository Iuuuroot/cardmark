"""v3.10.383 suspended practice."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_exclude(self):
        c=f.Card("q","a"); stats={c.id:{"suspended":True}}
        self.assertEqual(f.filter_cards([c],stats,exclude_suspended=True),[])
        self.assertEqual(len(f.filter_cards([c],stats)),1)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
