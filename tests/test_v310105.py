"""v3.10.109: foldable match tile reclaim."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FoldableMatchTests(unittest.TestCase):
    def test_narrow_rules(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("foldable match audit (280x653", css)
        tail = css[css.index("foldable match audit (280x653"):]
        self.assertIn("@media (max-width:300px)", tail)
        self.assertIn(".match-grid{gap:8px}", tail)
        self.assertIn(".match-tile{padding-inline:8px}", tail)
        self.assertIn("max(12px,env(safe-area-inset-left))", tail)
    def test_audit_guard_covers_280(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("match-tile-geometry'&&v.innerW<=430&&(v.cols!==2||v.textW<90)", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
