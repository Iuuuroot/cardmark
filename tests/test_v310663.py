"""v3.10.663: website downloads one verified version;
on-device OCR drops zero-width junk, full-width alnum."""
import json, pathlib, re, unittest
import flashdrill
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V663(unittest.TestCase):
    def test_docs_single_version_not_ahead(self):
        cur = json.loads(read("package.json"))["version"]
        vers = set(re.findall(r"3\.10\.\d+", read("docs/index.html")))
        self.assertEqual(len(vers), 1)
        doc_v = vers.pop()
        self.assertLessEqual(int(doc_v.split(".")[-1]),
                             int(cur.split(".")[-1]))
        self.assertIn(f"releases/download/v{doc_v}/",
                      read("docs/index.html"))
    def test_ocr_zero_width_and_fullwidth(self):
        cards = flashdrill.ocr_text_cards(
            ["ａｐｐｌｅ： 蘋\u200b果 １２３"])
        self.assertEqual(cards[0]["q"], "apple")
        self.assertNotIn("\u200b", cards[0]["a"])
        self.assertIn("123", cards[0]["a"])
    def test_release_note_plain_words(self):
        head = read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words", head)
        self.assertIn("白話", head)
if __name__ == "__main__":
    unittest.main()
