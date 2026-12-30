"""v3.10.384 suspend progress, theme bg, negated TF."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class T(unittest.TestCase):
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
    def test_negated_number(self):
        self.assertEqual(f._false_statement("不是1945年"), "1945年")
        self.assertEqual(f._false_statement("not 1945"), "1945")
    def test_mobile_guards(self):
        s = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("delete rec.suspended", s)
        self.assertIn("resumePhotoAfterKey", s)
        self.assertIn("documentElement.style.background", s)
        h = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
        self.assertIn("bgMap[saved.theme]", h)

if __name__ == "__main__":
    unittest.main()
