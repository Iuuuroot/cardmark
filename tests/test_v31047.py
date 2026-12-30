"""v3.10.74: liquid glass specular edges."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
class GlassTests(unittest.TestCase):
    def test_specular(self):
        css=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("--glass-spec",css)
        self.assertIn("inset 0 1px 0 var(--glass-spec)",css)
        self.assertIn("prefers-reduced-transparency",css)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
