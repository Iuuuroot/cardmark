"""v3.10.384 auto rollback."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_src(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("rollbackState(snapshot); return; }\n    closeSheet();\n    toast(t(\"autoDone\"",js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
