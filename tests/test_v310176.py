"""v3.10.384: render attribute writes guarded.

Identical lang/placeholder/aria writes per render tap;
setAttr + equality checks + cached theme label.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SetAttrTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function setAttr(el, name, value)", js)
        self.assertIn("themeBtn._label", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
