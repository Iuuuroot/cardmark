"""v3.10.384: Tags: line keeps following content (parity)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class TagsLineTests(unittest.TestCase):
    def test_desktop_reference(self):
        cards, _ = f.parse_text("## 法國首都？\nTags: geo\n巴黎\n")
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].answer, "巴黎")
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertNotIn('if (last === "q") last = "tags";', js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
