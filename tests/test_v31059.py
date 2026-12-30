"""v3.10.74: statistics 2x2 big numbers."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StatsBigNumberTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".dashboard{display:grid;grid-template-columns:1fr 1fr", css)
        self.assertIn(".stats-metrics strong{font-size:40px", css)
        self.assertIn(".dashboard strong{font-size:34px", css)
        self.assertIn("order:-1", css)
    def test_ids_unchanged(self):
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        for i in ("m-due","m-total","m-acc","m-streak",
                  "s-streak","s-total-reviewed","s-acc","s-due"):
            self.assertIn(f'id="{i}"', html)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
