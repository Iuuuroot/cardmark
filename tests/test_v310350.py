"""v3.10.384 folder-practice export naming."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_export_name_uses_folder(self):
        js = pathlib.Path("mobile/app.js").read_text()
        self.assertIn("function exportDisplayName()", js)
        self.assertIn("folderPractice.name", js)
        self.assertGreaterEqual(js.count("exportDisplayName()"), 5)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
