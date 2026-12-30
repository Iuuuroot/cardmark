"""v3.10.384 markdown URL emphasis / match clock / reverse speak."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
