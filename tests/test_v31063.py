"""v3.10.74: screenshot-audit UI fixes (today/deck/exam/
browser checkbox)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class ScreenshotFixTests(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
    def test_today_start_wraps_full_width(self):
        self.assertIn(".today-card{flex-wrap:wrap}", self.css)
        self.assertIn(".today-main{flex:1 1 160px}", self.css)
        self.assertIn(".today-start{flex:1 1 100%}", self.css)
    def test_deck_name_flexes(self):
        self.assertIn(".deck-open{justify-content:flex-start",
                      self.css)
        self.assertIn("#deck-name{flex:1 1 auto", self.css)
        self.assertIn(".deck-chevron{margin-left:auto}",
                      self.css)
    def test_exam_bar_left_aligned(self):
        self.assertIn("#exam-bar-text{text-align:left;"
                      "font-size:var(--text-sm)}",
                      self.css)
        self.assertIn(".exam-exit{white-space:nowrap}",
                      self.css)
    def test_checkbox_square(self):
        # sheet input min-height:54px must not stretch the
        # 44px checkbox hit box; override comes after it
        self.assertIn(".browser-item input{min-height:44px}",
                      self.css)
        self.assertGreater(
            self.css.index(".browser-item input{min-height:44px}"),
            self.css.index(".sheet-card input{line-height:1.5;"
                           "min-height:54px}"))
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
