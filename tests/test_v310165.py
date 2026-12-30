"""v3.10.384: swipe paint writes quantised.

120Hz pointermove wrote three custom properties, dataset
and a class on every event during card swipe. Paint now
writes only when the half-pixel position, direction or
armed state changes; the armed haptic edge is still
evaluated per event.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SwipePaintTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("press.paintKey", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
