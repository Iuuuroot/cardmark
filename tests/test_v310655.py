"""v3.10.655: Phase4 fluidity and cross-platform layout."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V655(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        for p in ["package.json","pyproject.toml","mobile/sw.js","installer/cardmark.iss","mobile/app.js"]:
            self.assertIn(v, read(p), p)
        for p in [".github/workflows/build-apk.yml",".github/workflows/build-exe.yml"]:
            self.assertIn("Smooth on phone and desktop", read(p), p)
    def test_phase4(self):
        css, js, html = read("mobile/style.css"), read("mobile/app.js"), read("mobile/index.html")
        block = css.split("v3.10.655")[1]
        for k in ["card-refresh-in","min-width:900px","max-width:720px",
                  "max-width:360px","focus-visible","content-visibility:auto"]:
            self.assertIn(k, block)
        self.assertNotIn("touch-action:", block)
        self.assertIn("refresh-in", js)
        self.assertIn("空白鍵顯示答案", js)
        # anti-flicker: theme painted before stylesheet
        self.assertIn('html[data-theme="night"]', html)
if __name__ == "__main__":
    unittest.main()
