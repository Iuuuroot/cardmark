"""v3.10.384: rolling digits roll from the previous value.

rollNumber rebuilt every strip at translateY(0), so a due
count dropping 42 -> 7 still spun upward through every
intermediate digit — direction opposite the change. Strips
now start at the previous digits (right-aligned; new leading
positions start at 0) and release will-change after settling.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class RollDirectionTests(unittest.TestCase):
    def test_js(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("prevDigits", js)
        self.assertIn('prevAt >= 0 ? prevDigits[prevAt] : "0"', js)
        self.assertIn('strip.style.willChange = "auto"', js)
        self.assertNotIn('strip.style.transform = "translateY(0)"', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
