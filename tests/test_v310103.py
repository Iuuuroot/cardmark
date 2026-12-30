"""v3.10.109: foldable text-column reclaim."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class FoldableTextColumnTests(unittest.TestCase):
    def test_chevron_hidden_narrow(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("foldable text-column audit (280x653", css)
        tail = css[css.index("foldable text-column audit (280x653"):]
        self.assertIn("@media (max-width:300px)", tail)
        self.assertIn(".deck-chevron{display:none}", tail)
        self.assertIn(".deck-cover{width:26px;height:26px}", tail)
        self.assertIn(".plan-ring-wrap,.plan-ring{width:44px;height:44px}", tail)
    def test_audit_guards_cover_280(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("deck-row-geometry'&&v.innerW<=360", audit)
        self.assertIn("plan-card-geometry'&&v.innerW<=360", audit)
        self.assertIn("banner-geometry'&&v.innerW<=360", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
