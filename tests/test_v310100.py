"""v3.10.109: desktop compact dashboard roomy spacing."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class DesktopDashboardTests(unittest.TestCase):
    def test_roomy_rules(self):
        src = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")
        self.assertIn("Desktop screenshot audit", src)
        self.assertIn("roomy = compact and h >= scaled_px(220)", src)
        self.assertIn("124 if roomy else 104 if compact else 132", src)
        self.assertIn("(20 if roomy else 18) if compact else 24", src)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
