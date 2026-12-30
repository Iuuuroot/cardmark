"""v3.10.384 dark bands."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_dark(self):
        rows=[1.0]*1000
        for y in range(100,160): rows[y]=0.8
        for y in range(300,380): rows[y]=0.8
        self.assertEqual(len(f.content_bands(rows)),2)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
