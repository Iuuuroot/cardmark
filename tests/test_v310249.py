"""v3.10.249: release notes describe current run."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class NotesTests(unittest.TestCase):
    def test_notes_current(self):
        for name in ["build-apk.yml", "build-exe.yml"]:
            y = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
            self.assertIn("Match crash fix", y)
            self.assertIn("v3.10.166-247", y)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.249")
if __name__ == "__main__":
    unittest.main()
