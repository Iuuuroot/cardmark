"""v3.10.74: metric digit selector scoping."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MetricDigitTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".dashboard>div>span", css)
        self.assertIn(".stats-metrics>div>span", css)
        self.assertIn(".dashboard strong .nf-digit", css)
        self.assertIn("-webkit-line-clamp:2", css)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.106")
if __name__ == "__main__":
    unittest.main()
