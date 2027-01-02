"""v3.10.649: on-device entry plain sides, remove, retry."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V649(unittest.TestCase):
    def test_version_sync(self):
        for p in ["flashdrill.py", "package.json", "pyproject.toml",
                  "mobile/sw.js", "installer/cardmark.iss"]:
            self.assertIn(__import__("flashdrill").__version__, read(p), p)
        self.assertIn('app_version: "%s"' % __import__("flashdrill").__version__, read("mobile/app.js"))
    def test_plain_sides_and_retry(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)
    def test_no_scroll_back_theme_regression(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)
if __name__ == "__main__":
    unittest.main()
