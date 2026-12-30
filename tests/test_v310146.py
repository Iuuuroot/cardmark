"""v3.10.384: stats hero light sweep (Paper Shaders, native).

Design-resources sweep: liquid/flowing material, restrained.
One soft sheen sweep across the stats hero as it rises —
transform-only pseudo-element, 5% fg tint, no WebGL, no
loop. Reduced motion and forced-colors remove it.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class HeroSheenTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".stats-hero::after", css)
        self.assertIn("@keyframes hero-sheen", css)
        self.assertIn("animation:hero-sheen .9s", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
