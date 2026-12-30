"""v3.10.384 image path guard."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_unc_and_abs(self):
        self.assertIsNone(f.resolve_image_path("/tmp/deck.md",r"\\host\share\x.jpg"))
        self.assertIsNone(f.resolve_image_path("/tmp/deck.md","/etc/passwd"))
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
