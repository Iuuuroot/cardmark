"""v3.10.109: foldable icon-row touch floor."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FoldableIconRowTests(unittest.TestCase):
    def test_wrap_rule(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("foldable audit (280x653", css)
        tail = css[css.index("foldable audit (280x653"):]
        self.assertIn("@media (max-width:300px)", tail)
        self.assertIn(".hint-next.icon-row{flex-wrap:wrap}", tail)
        self.assertIn("flex:1 1 30%", tail)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("[280,653,false]", audit)
        self.assertIn("minBtnW<44", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
