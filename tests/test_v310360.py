"""v3.10.384 external stats merge keeps dict identity."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_in_place_merge(self):
        src = pathlib.Path("flashdrill_app.py").read_text()
        self.assertIn("self.stats.update(merged_stats)", src)
        self.assertNotIn("self.stats, self.daily = \\", src)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
