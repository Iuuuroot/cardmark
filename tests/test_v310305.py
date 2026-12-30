"""v3.10.383 typed linear."""
import time, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_fast(self):
        s=time.time(); f.normalize_typed_answer("[1,2]"*20000)
        self.assertLess(time.time()-s,2)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
