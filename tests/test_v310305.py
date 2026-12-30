"""v3.10.384 typed linear."""
import time, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_fast(self):
        s=time.time(); f.normalize_typed_answer("[1,2]"*20000)
        self.assertLess(time.time()-s,2)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
