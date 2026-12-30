"""v3.10.74: big-font/long-content screenshot audit —
stats week columns may shrink below min-content (7th
column was offscreen at 360px + html 21px); browser
rows clamp long Q/A to four lines with due/acc/tags
on a meta line the clamp cannot eat."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class WeekChartTests(unittest.TestCase):
    def test_week_col_shrinks(self):
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(".week-col{min-width:0}", css)
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("week-geometry", audit)
        self.assertIn("WEEK CHART OFFSCREEN", audit)

class BrowserClampTests(unittest.TestCase):
    def test_row_structure(self):
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        self.assertIn('main.className = "browser-text"', js)
        self.assertIn('meta.className = "browser-meta"', js)
        # meta keeps due/accuracy/tags outside the clamp
        meta_at = js.index('meta.className = "browser-meta"')
        self.assertIn("rec.due", js[meta_at:meta_at + 400])
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn("-webkit-line-clamp:4", css)
        self.assertIn(".browser-meta{", css)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
