"""v3.10.384: release notes describe current run."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class NotesTests(unittest.TestCase):
    def test_notes_current(self):
        for name in ["build-apk.yml", "build-exe.yml"]:
            y = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
            self.assertIn("photo cards Gemini", y)
            self.assertIn("suspend removed", y)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
