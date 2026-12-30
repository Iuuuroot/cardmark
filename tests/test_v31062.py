"""v3.10.74: desktop dashboard 2x2 metrics."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class Desktop2x2Tests(unittest.TestCase):
    def setUp(self):
        self.src = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")
    def test_canvas_height(self):
        self.assertIn("height=scaled_px(296)", self.src)
    def test_two_columns(self):
        self.assertIn("cell = (w - 2 * pad) / 2", self.src)
        self.assertIn("x = pad + (i % 2) * cell", self.src)
        self.assertIn("row = i // 2", self.src)
        self.assertIn("value_size = (20 if roomy else 18) if compact else 24", self.src)
    def test_hit_rects_shifted(self):
        self.assertIn("plan_y = scaled_px(180)", self.src)
        self.assertIn("row_y = scaled_px(236)", self.src)
        self.assertIn("scaled_px(174) <= y < scaled_px(236)", self.src)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
