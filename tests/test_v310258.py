"""v3.10.384 suspended due."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_clean_suspended(self):
        self.assertNotIn("suspended", f._clean_record({"suspended":"false","right":1}))
        self.assertIs(f._clean_record({"suspended":"true"})["suspended"], True)
    def test_mobile_order(self):
        i=JS.index("if (cleanBool(rec.suspended)) continue;\n    if (isDue) due++;")
        self.assertGreater(i,0)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
