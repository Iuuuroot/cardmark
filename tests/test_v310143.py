"""v3.10.384: stats panels reveal on scroll (GSAP principle).

Learned from @halfxai's design-resources post (GSAP Skills:
scroll choreography), native zero-dependency: stats panels
below the fold played list-rise on page open, unseen.
IntersectionObserver now reveals each panel once as it
enters; no IO / reduced motion leaves panels visible.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ScrollRevealTests(unittest.TestCase):
    def test_js_css(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("new IntersectionObserver", js)
        self.assertIn('panel.classList.add("scroll-reveal")', js)
        self.assertIn(".stats-panel.scroll-reveal.in", css)
        self.assertIn("prefers-reduced-motion:reduce", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
