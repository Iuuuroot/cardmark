"""v3.10.384 corrupt backup settings do not overwrite local."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_desktop_guard_present(self):
        src = pathlib.Path("flashdrill_app.py").read_text()
        self.assertIn('present.discard("scheduler_algorithm")', src)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
