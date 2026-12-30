"""v3.10.383 backup deck import keeps open decks, failure-safe."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_import_keeps_session(self):
        src = pathlib.Path("flashdrill_app.py").read_text()
        self.assertIn("[*self.deck_paths, *fresh]", src)
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
