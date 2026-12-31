"""v3.10.384: suspend removed, toast raised, soft themes."""
import colorsys, pathlib, re, unittest
import flashdrill_app as app
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_no_suspend_entry(self):
        html, js, app = read("mobile/index.html"), read("mobile/app.js"), read("flashdrill_app.py")
        for needle in ('id="suspend"', 'id="restore-suspended"',
                       'id="suspended-sheet"', "暫停這張", "暫停的卡",
                       "7 天後自動還原"):
            self.assertNotIn(needle, html); self.assertNotIn(needle, js)
            self.assertNotIn(needle, app)
        self.assertNotIn("btn_suspend", app)
        self.assertNotIn("btn_restore_suspended", app)
    def test_legacy_suspended_back_in_practice(self):
        card = f.Card("q", "a")
        stats = {card.id: {"suspended": True, "suspendedUntil": 1}}
        self.assertEqual(f.restore_suspended(stats), 1)
        self.assertEqual([c.question for c in
                          f.practice_scope_cards([card], stats, "all")],
                         ["q"])
        self.assertIn("delete rec.suspended", read("mobile/app.js"))
        self.assertIn("restore_suspended(self.stats)",
                      read("flashdrill_app.py"))
    def test_toast_above_bottom_row(self):
        css = read("mobile/style.css")
        self.assertIn("bottom:calc(104px + env(safe-area-inset-bottom))", css)
        self.assertNotIn("bottom:calc(28px", css)
        self.assertIn("body.sheet-open #toast{bottom:auto;", css)
    def test_themes_soft_aa(self):
        def lum(h):
            c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
            c=[x/12.92 if x<=0.03928 else ((x+0.055)/1.055)**2.4 for x in c]
            return .2126*c[0]+.7152*c[1]+.0722*c[2]
        for name,t in app.THEMES.items():
            if name in ("light","night"): continue
            r,g,b=[int(t["accent"][i:i+2],16)/255 for i in (1,3,5)]
            self.assertLess(colorsys.rgb_to_hls(r,g,b)[2],0.5,name)
            la,lb=lum(t["accent_fg"]),lum(t["accent"])
            self.assertGreaterEqual((max(la,lb)+.05)/(min(la,lb)+.05),4.5,name)
    def test_theme_menu_and_photo_wording(self):
        self.assertEqual(len(app.THEMES), 24)
        css, js, html = read("mobile/style.css"), read("mobile/app.js"), read("mobile/index.html")
        self.assertIn("grid-template-columns:repeat(2,1fr)", css)
        self.assertIn("theme-preview", js)
        # v3.10.414: main button flips side but returns to
        # the remembered colour pick for that side.
        self.assertIn("toggleThemeChoice(state)", js)
        for needle in ("照片放題目面", "照片放答案面",
                       "本機做卡（已連結 Gemini 時先給 Gemini 做）",
                       "Gemini 自動做卡（需 Key）",
                       "測驗時會先看到這張照片"):
            self.assertIn(needle, html + js)
        self.assertNotIn("照片在正面", html + js)
        app_src = read("flashdrill_app.py")
        self.assertIn("本機做卡（已連結 Gemini 時先給 Gemini 做）", app_src)
        self.assertIn('"image_in_question": "題目面"', app_src)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
