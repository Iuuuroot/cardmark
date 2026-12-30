"""v3.10.276: empty-state icons write once.

render()/renderStats re-parsed the same SVG every tap/frame.
dataset-guarded setIcon writes only on change.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SetIconTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function setIcon(el, name)", js)
        self.assertIn('setIcon($("empty-icon")', js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.276")
if __name__ == "__main__":
    unittest.main()
