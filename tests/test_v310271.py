"""v3.10.276 leech negative-count clamp."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
class T(unittest.TestCase):
    def test_leech_clamp(self):
        self.assertTrue(f.is_leech({"right":-1,"wrong":3,"ease":1.6}))
        self.assertFalse(f.is_leech({"right":5,"wrong":0,"ease":2.5}))
    def test_version(self): self.assertEqual(f.__version__,"3.10.276")
if __name__=="__main__": unittest.main()
