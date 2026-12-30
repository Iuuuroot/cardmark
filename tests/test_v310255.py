"""v3.10.384 optimization."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_feature(self):
        marker = {253:"function safeFileName",254:"deck-rename-input",255:'"export-csv", t("exportCsv")'}[255]
        self.assertIn(marker, JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
