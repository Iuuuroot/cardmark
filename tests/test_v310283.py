"""v3.10.384 mobile drop/share/merge."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_routes_and_names(self):
        self.assertIn('endsWith(".cardmark.json")) return "share-file"',JS)
        self.assertIn('parseImportText(text, "tsv", []).cards',JS)
        self.assertIn('safeFileName(pack.name, "cardmark")',JS)
        # v3.10.458: name is single-line (shareSingleLine),
        # not just display-safe/trimmed.
        self.assertIn('[...cleanName].slice(0, 120)',JS)
        self.assertIn('["favorite", "suspended"]',JS)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
