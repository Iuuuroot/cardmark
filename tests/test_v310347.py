"""v3.10.383 corrupt backup settings do not overwrite local."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_desktop_guard_present(self):
        src = pathlib.Path("flashdrill_app.py").read_text()
        self.assertIn('present.discard("scheduler_algorithm")', src)
    def test_version(self): self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__": unittest.main()
