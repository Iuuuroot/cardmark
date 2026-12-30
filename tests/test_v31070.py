"""v3.10.74: plan subtitle unclamped (English 320px
needed four lines); match tile text span clamps to
five lines (174px tiles), aria-label keeps full text."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class UnclampTests(unittest.TestCase):
    def test_plan_subtitle_full(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(
            ".plan-main small{display:block;"
            "-webkit-line-clamp:none;", css)

    def test_match_tile_clamp(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(".match-tile-text{display:-webkit-box;",
                      css)
        self.assertIn("-webkit-line-clamp:5;", css)
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        self.assertIn('tileText.className = "match-tile-text"',
                      js)
        self.assertIn('btn.setAttribute("aria-label", tile.text)',
                      js)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
