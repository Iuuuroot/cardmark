"""v3.10.384 symbol normalize."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_symbols(self):
        self.assertNotEqual(f.normalize_answer("2+2"),f.normalize_answer("2-2"))
        self.assertNotEqual(f.normalize_answer("C++"),f.normalize_answer("C#"))
        self.assertNotIn("occ:",f.markdown_to_html("{{occ:1,2,3,4:heart}} x"))
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
