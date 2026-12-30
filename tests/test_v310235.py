"""v3.10.383: release notes top line matches shipped content."""
import pathlib, re, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class NotesAlignmentTests(unittest.TestCase):
    def test_top_notes_line_current(self):
        for name in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / name).read_text(
                encoding="utf-8")
            top = re.findall(r"- \*\*v[\d.]+ — (.*?)\*\*", body)[0]
            # bump rewrites the number only; content must be
            # re-aligned each chunk or this guard fails.
            self.assertIn("Photo/draw cards", top, name)
            self.assertIn("auto-make cards", top, name)
            self.assertNotIn("theme crossfades", top, name)
    def test_version(self):
        self.assertEqual(f.__version__, "3.10.383")
if __name__ == "__main__":
    unittest.main()
