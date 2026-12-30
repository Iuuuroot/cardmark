"""v3.10.276 typed astral shield."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_shield_utf16(self):
        self.assertIn('const shielded = text.split("");',JS)
        self.assertNotIn("const shielded = [...text];",JS)
    def test_desktop_reference(self):
        self.assertEqual(f.normalize_typed_answer("😀 a|b"),"a|b")
        self.assertEqual(f.normalize_typed_answer("😀😀 |x|"),"|x|")
    def test_version(self): self.assertEqual(f.__version__,"3.10.276")
if __name__=="__main__": unittest.main()
