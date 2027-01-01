"""v3.10.645: Gemini link three steps, website synced to v644."""
import pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
class GeminiLinkTest(unittest.TestCase):
    def test_three_steps_and_honest_note(self):
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("這是貼 Key，不是登入",js)
        self.assertIn("Google 沒有開放讓 App 直接用你的 Gemini 帳號登入",js)
        self.assertIn("pasting a key, not signing in",js)
    def test_auto_link_on_return(self):
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("tryAutoLinkGemini",js)
        self.assertIn("geminiLinkAt = Date.now()",js)
        self.assertIn("600000",js)
    def test_website_points_at_v644(self):
        html=(ROOT/"docs/index.html").read_text(encoding="utf-8")
        self.assertIn("releases/tag/v3.10.644",html)
        self.assertIn("96.5 MB",html); self.assertIn("96 MB",html)
        self.assertNotIn("v3.10.641",html)
    def test_version_bumped(self):
        import flashdrill as _f; self.assertIn(chr(34)+_f.__version__+chr(34),(ROOT/"package.json").read_text())
        import flashdrill as _f; self.assertIn("cardmark-v"+_f.__version__,(ROOT/"mobile/sw.js").read_text())
    def test_scroll_repair_untouched(self):
        css=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
        layer=css.split("v3.10.644 scroll repair")[1]
        self.assertIn("overflow-y:visible",layer)
        self.assertIn('[id$="-sheet"]',css)
if __name__=="__main__": unittest.main()
