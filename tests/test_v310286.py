"""v3.10.383 mobile encoding."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_no_fixed_utf8_reads(self):
        self.assertNotIn("file.text()",JS)
        self.assertIn("function decodeTextBytes",JS)
        self.assertIn("readImportFileText(file)",JS)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
