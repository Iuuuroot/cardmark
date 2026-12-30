"""v3.10.383 image path guard."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_unc_and_abs(self):
        self.assertIsNone(f.resolve_image_path("/tmp/deck.md",r"\\host\share\x.jpg"))
        self.assertIsNone(f.resolve_image_path("/tmp/deck.md","/etc/passwd"))
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
