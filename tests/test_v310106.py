"""v3.10.109: foldable filter-chip rows."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FoldableChipTests(unittest.TestCase):
    def test_narrow_rules(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("foldable filter-chip audit (280x653", css)
        tail = css[css.index("foldable filter-chip audit (280x653"):]
        self.assertIn("@media (max-width:300px)", tail)
        self.assertIn(".browser-sort{flex-wrap:nowrap;overflow-x:auto;", tail)
        self.assertIn(".browser-sort .pill{flex:0 0 auto}", tail)
    def test_audit_guards(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("chip-geometry'&&v.innerW<=430&&(v.maxH>46||v.rows>4)", audit)
        self.assertIn("inHScroll", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
