"""v3.10.383 desktop photo draft decode."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_draft_decode(self):
        src = pathlib.Path("flashdrill_app.py").read_text()
        self.assertIn("opened.draft(", src)
        self.assertIn("200_000_000", src)
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
