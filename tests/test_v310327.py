"""v3.10.384 print image guard."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_guard(self):
        self.assertNotIn("<img",f.markdown_to_html("![x](/etc/passwd.png)"))
        self.assertNotIn("<img",f.markdown_to_html("![x](//tracker.example/p.png)"))
        self.assertIn("<img",f.markdown_to_html("![x](assets/a.jpg)"))
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
