"""v3.10.383: MC unbuildable mid-session explains itself."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class McNoTests(unittest.TestCase):
    def test_feedback_shown(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('setText(fb0, t("mcNo"));', js)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__":
    unittest.main()
