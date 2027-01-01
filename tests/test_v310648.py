"""v3.10.648: APK licence fix, back layering, theme layer."""
import pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
def lum(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)
def mix(a, b, p):
    return "#%02x%02x%02x" % tuple(
        round(int(a[i:i+2], 16) * p + int(b[i:i+2], 16) * (1 - p))
        for i in (1, 3, 5))
class V648(unittest.TestCase):
    def test_version_sync(self):
        for p in ["flashdrill.py", "package.json", "pyproject.toml",
                  "mobile/sw.js", "installer/cardmark.iss"]:
            self.assertIn(__import__("flashdrill").__version__, read(p), p)
        self.assertIn('app_version: "%s"' % __import__("flashdrill").__version__, read("mobile/app.js"))
    def test_apk_licence(self):
        apk = read(".github/workflows/build-apk.yml")
        self.assertIn("node_modules/tesseract.js/LICENSE.md", apk)
        self.assertNotIn("cp node_modules/tesseract.js/LICENSE ", apk)
        self.assertIn("licence not found", apk)  # still fails hard
        self.assertIn("LICENSE-tesseract.js.txt", apk)
        self.assertIn("missing OCR asset", apk)
    def test_back_layering(self):
        src = read("mobile/app.js")
        self.assertIn("function backActionPlan", src)
        self.assertIn("cardmarkBack", src)
        self.assertIn("backIsField", src)
        self.assertIn('dispatchShortcut("close")', src)
    def test_theme_contrast_all_24(self):
        css = read("mobile/style.css")
        head = css.split(".theme-grid")[0]
        themes = re.findall(r':root(?:\[data-theme="(\w+)"\])?\{([^}]*)\}', head)
        seen = 0
        for name, body in themes:
            v = dict(re.findall(r'(--[\w-]+):(#[0-9a-f]{6})', body))
            if "--accent" not in v: continue
            seen += 1
            card = mix(v["--panel"], v["--bg"], .52)
            self.assertGreaterEqual(ratio(v["--fg"], v["--bg"]), 7, name)
            self.assertGreaterEqual(ratio(v["--fg"], card), 7, name)
            self.assertGreaterEqual(
                ratio(v["--accent-fg"], v["--accent"]), 4.5, name)
        self.assertEqual(seen, 24)
        layer = css.split("v3.10.648 theme layer")[1]
        self.assertNotIn("overflow:", layer)
        self.assertNotIn("touch-action:", layer)
if __name__ == "__main__":
    unittest.main()
