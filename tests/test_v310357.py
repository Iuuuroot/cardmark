"""v3.10.383 .apkg note scan cap disclosed and widened."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_scan_wider(self):
        src = pathlib.Path("flashdrill.py").read_text()
        self.assertIn("IMPORT_MAX_CARDS * 20", src)
        self.assertIn("notes scanned", src)
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
