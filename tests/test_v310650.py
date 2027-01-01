"""v3.10.650: guided Learn path, one next step."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V650(unittest.TestCase):
    def test_version_sync(self):
        v = __import__("flashdrill").__version__
        for p in ["flashdrill.py", "package.json", "pyproject.toml",
                  "mobile/sw.js", "installer/cardmark.iss"]:
            self.assertIn(v, read(p), p)
        self.assertIn('app_version: "%s"' % v, read("mobile/app.js"))
    def test_guided_path_plain(self):
        src, html = read("mobile/app.js"), read("mobile/index.html")
        self.assertIn("function learnPathPlan", src)
        self.assertIn("照著學就好", src)
        self.assertIn("不用選模式", src)
        self.assertIn("免費、不用帳號，進度只存在這台裝置", src)
        self.assertIn('id="learn-path-start"', html)
        self.assertIn('id="learn-path-bar"', html)
        # one button reuses existing Learn / exam, no new mode
        self.assertIn('$("learn-path-start").addEventListener', src)
        self.assertIn('data-mode="all"', html)
    def test_no_scroll_back_theme_regression(self):
        css = read("mobile/style.css")
        block = css.split("v3.10.650")[1]
        self.assertNotIn("touch-action:", block)
        self.assertIn("function backActionPlan", read("mobile/app.js"))
if __name__ == "__main__":
    unittest.main()
