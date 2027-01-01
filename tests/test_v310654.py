"""v3.10.654: slim horizontal bottom nav."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V654(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        for p in ["package.json","pyproject.toml","mobile/sw.js","installer/cardmark.iss"]:
            self.assertIn(v, read(p), p)
        for p in [".github/workflows/build-apk.yml",".github/workflows/build-exe.yml"]:
            self.assertIn("Slim bottom bar", read(p), p)
    def test_slim_nav(self):
        css, html = read("mobile/style.css"), read("mobile/index.html")
        block = css.split("v3.10.654")[1]
        for k in ["height:56px","flex-direction:row","flex-wrap:nowrap",
                  "white-space:nowrap","height:48px",
                  "padding-bottom:calc(80px"]:
            self.assertIn(k, block)
        self.assertNotIn("touch-action:", block)
        self.assertEqual(html.count('class="bottom-nav-btn'), 3)
if __name__ == "__main__":
    unittest.main()
