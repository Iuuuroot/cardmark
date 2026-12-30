"""v3.10.383 literal [...] is not inferred cloze on mobile."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
