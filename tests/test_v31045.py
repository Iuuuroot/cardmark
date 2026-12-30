"""v3.10.74: NumberFlow-style rolling digits."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class RollTests(unittest.TestCase):
    def test_roll_number(self):
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function rollNumber",js)
        self.assertIn("prefers-reduced-motion",js)
        self.assertIn('rollNumber($("m-due")',js)
        self.assertIn('rollNumber($("stats-percent")',js)
        css=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".nf-strip",css); self.assertIn("tabular-nums",css)
        self.assertIn("@media (prefers-reduced-motion:reduce){.nf-strip",css)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
