"""v3.10.74: drop-to-import."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DropTests(unittest.TestCase):
    def test_route_and_overlay(self):
        js = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
        html = (ROOT/"mobile/index.html").read_text(encoding="utf-8")
        self.assertIn("function dropRoute", js)
        self.assertIn('addEventListener("drop"', js)
        self.assertIn('id="drop-overlay"', html)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
