"""v3.10.384: #columns unknown names skipped (parity)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ColumnsTests(unittest.TestCase):
    def test_desktop_reference(self):
        cards, _ = f.parse_import_text(
            "#separator:tab\n#columns:Front\tBack\tDeck\tTags\n"
            "Q1\tA1\tMyDeck\ttag1 tag2\n")
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].tags, ["tag1", "tag2"])
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn('mapped.includes("q")', js)
        self.assertIn('["q", "a", "tags", "hint", "ignore"].includes(h)', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
