"""v3.10.384 encoding warning surfaced on import."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_warning_wired(self):
        js = pathlib.Path("mobile/app.js").read_text()
        self.assertIn("lastEncodingWarning = decoded.warning", js)
        self.assertGreaterEqual(js.count("encodingWarningToast();"), 5)
        self.assertIn("encodingAmbiguous", js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
