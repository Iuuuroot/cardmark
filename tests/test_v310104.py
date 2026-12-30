"""v3.10.109: foldable stats/sheet reclaim."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FoldableStatsSheetTests(unittest.TestCase):
    def test_narrow_rules(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("foldable stats/sheet audit (280x653", css)
        tail = css[css.index("foldable stats/sheet audit (280x653"):]
        self.assertIn("@media (max-width:300px)", tail)
        self.assertIn(".stats-ring-wrap{width:56px;height:56px}", tail)
        self.assertIn("grid-auto-columns:12px;gap:2px", tail)
        self.assertIn("body{padding-left:10px;padding-right:10px}", tail)
        self.assertIn("flex-direction:column-reverse", tail)
    def test_audit_guards_cover_280(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        for key in ("stats-hero-geometry'&&v.dateW<130",
                    "badges-geometry'&&v.cellW<80",
                    "heatmap-geometry'&&(v.scrollW",
                    "grade-geometry'&&(v.count<4",
                    "sheet-head-geometry'&&(v.titleH>40"):
            self.assertIn(key, audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
