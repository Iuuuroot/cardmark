"""v3.10.651: bottom 3 doors, button-only reveal, undo toast."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V651(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        for p in ["flashdrill.py","package.json","pyproject.toml","mobile/sw.js","installer/cardmark.iss"]:
            self.assertIn(v, read(p), p)
    def test_bottom_nav_and_undo(self):
        html, src, css = read("mobile/index.html"), read("mobile/app.js"), read("mobile/style.css")
        for k in ['data-nav="home"','data-nav="create"','data-nav="library"','id="undo-toast"','id="reveal"']:
            self.assertIn(k, html)
        self.assertIn("bottom-nav", src); self.assertIn("undo-toast-btn", src)
        self.assertIn("--ok:", css); self.assertIn("prefers-reduced-motion", css)
        block = css.split("v3.10.651")[1]
        self.assertNotIn("touch-action:", block)
        self.assertIn("function backActionPlan", src)
if __name__ == "__main__":
    unittest.main()
