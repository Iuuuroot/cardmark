"""v3.10.93: study-plan card text column reclaimed at 320px."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class PlanCardTests(unittest.TestCase):
    def test_very_narrow_plan_card(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("plan-card squeeze audit", css)
        self.assertIn(".plan-card{padding-inline:12px;gap:8px}", css)
        self.assertIn(".plan-ring-wrap,.plan-ring{width:48px;height:48px}", css)
    def test_audit_guard(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(encoding="utf-8")
        self.assertIn("plan-card-geometry", audit)
        self.assertIn("PLAN CARD TEXT SQUEEZED", audit)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
