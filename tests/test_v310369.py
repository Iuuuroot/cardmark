"""v3.10.384 desktop Gemini photo cards, theme swatches, icon row."""
import pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
class T(unittest.TestCase):
 def test_version(self):
  import flashdrill as f; self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
 def test_desktop_gemini_and_swatches(self):
  s=(ROOT/"flashdrill_app.py").read_text(encoding="utf-8")
  for k in ("parse_gemini_cards","gemini_error_kind","theme_swatches",".cardmark-gemini-key"): self.assertIn(k,s)
 def test_icon_row_floor(self):
  s=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
  self.assertIn("@media (max-width:430px)",s); self.assertIn("@media (max-width:340px)",s)
if __name__=="__main__": unittest.main()
