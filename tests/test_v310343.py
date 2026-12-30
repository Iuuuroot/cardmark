"""v3.10.384 backup restore never regresses best scores."""
import unittest
import flashdrill as f
import flashdrill_app as app
class T(unittest.TestCase):
    def test_merge_best(self):
        self.assertEqual(app._merge_best("sprint_best", 50, 0), 50)
        self.assertEqual(app._merge_best("blocks_best", 0, 30), 30)
        self.assertEqual(app._merge_best("match_best_6", 45, 0), 45)
        self.assertEqual(app._merge_best("match_best_6", 45, 38.5), 38.5)
        self.assertEqual(app._merge_best("match_best_6", None, None), 0)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
