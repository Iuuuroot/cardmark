"""v3.10.384: mobile markdown boundary parity."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class MdParityTests(unittest.TestCase):
    def test_mobile_cases_present(self):
        js = (ROOT / "tests/test_mobile.mjs").read_text(encoding="utf-8")
        self.assertIn("snake_case_word", js)
        self.assertIn("my%20photo%20(1).jpg", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
