"""v3.10.384: number healing parity (fullwidth/hex)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class NumberHealTests(unittest.TestCase):
    def test_parse_py_number(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function parsePyNumber(value)", js)
        self.assertGreaterEqual(js.count("parsePyNumber("), 5)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
