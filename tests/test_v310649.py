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
        src, html = read("mobile/app.js"), read("mobile/index.html")
        self.assertIn("題目面（測驗時先看到）", src)
        self.assertIn("答案面（翻面才看到）", src)
        self.assertIn("local-preview-label", src)
        self.assertIn("local-preview-remove", src)
        self.assertIn("row.dataset.idx", src)
        self.assertIn("localPreviewEmpty", src)
        self.assertIn('id="local-fallback-retry"', html)
        self.assertIn("再試一次本機做卡（不上傳）", html)
        # local still never uploads; only Gemini button does
        self.assertIn("本機做卡（不上傳）", src)
        self.assertIn("改用 Gemini 自動做卡（會上傳）", src)
    def test_no_scroll_back_theme_regression(self):
        css = read("mobile/style.css")
        block = css.split("v3.10.649")[1].split("/*")[0]
        self.assertNotIn("overflow:", block)
        self.assertNotIn("touch-action:", block)
        self.assertIn("function backActionPlan", read("mobile/app.js"))
if __name__ == "__main__":
    unittest.main()
