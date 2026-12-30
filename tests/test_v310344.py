"""v3.10.383 suspended-cards list sheet."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_sheet_wired(self):
        html = pathlib.Path("mobile/index.html").read_text()
        js = pathlib.Path("mobile/app.js").read_text()
        for needle in ('id="suspended-sheet"', 'id="suspended-list"',
                       'id="suspended-all"', 'id="suspended-close"'):
            self.assertIn(needle, html)
        self.assertIn("function suspendedCards", js)
        self.assertIn('showSheet("suspended-sheet")', js)
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
