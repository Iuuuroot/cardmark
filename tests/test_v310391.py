"""v3.10.391: settings plain words + desktop SM-2 greying of
FSRS-only controls (mobile parity)."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310391(unittest.TestCase):
    def test_plain_grouping_and_switch_hints(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        for text in ("設定與外觀", "新增卡片",
                     "不支援震動的手機",
                     "每次練習順序都打亂",
                     "複習排程（決定下次何時複習）",
                     "SM-2 是經典排程，不用調",
                     "How much you want to remember"):
            self.assertIn(text, js)
        self.assertIn('data-i18n="hapticsHint"', html)
        self.assertIn('data-i18n="schedulerHint"', html)
        # Jargon gone from settings copy on both platforms.
        app = read("flashdrill_app.py")
        for text in (js, app):
            self.assertNotIn("排程演算法", text)
            self.assertNotIn("FSRS desired retention", text)
            self.assertNotIn("SM-2 到期分布", text)
            self.assertNotIn("SM-2 due distribution", text)
    def test_desktop_fsrs_controls_grey_under_sm2(self):
        app = read("flashdrill_app.py")
        self.assertIn("def set_enabled", app)
        self.assertIn('fsrs_widgets["retention"].set_enabled(fsrs_on)',
                      app)
        self.assertIn('state="normal" if fsrs_on else "disabled"',
                      app)
        # Applied on dialog open, not only after toggling.
        self.assertIn("paint_algo()  # apply SM-2 greying on open",
                      app)
        # Plain switch names.
        self.assertIn("反過來練（先看答案）", app)
        self.assertIn("減少動畫", app)
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))
if __name__ == "__main__":
    unittest.main()
