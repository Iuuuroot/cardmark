"""v3.10.662: website downloads one verified version;
on-device OCR drops spaces by CJK punctuation."""
import json, pathlib, re, unittest
import flashdrill
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V662(unittest.TestCase):
    def test_docs_single_version_not_ahead(self):
        cur = json.loads(read("package.json"))["version"]
        vers = set(re.findall(r"3\.10\.\d+", read("docs/index.html")))
        self.assertEqual(len(vers), 1)
        doc_v = vers.pop()
        self.assertLessEqual(int(doc_v.split(".")[-1]),
                             int(cur.split(".")[-1]))
        self.assertIn(f"releases/download/v{doc_v}/",
                      read("docs/index.html"))
    def test_ocr_cjk_punctuation_spaces(self):
        cards = flashdrill.ocr_text_cards(
            ["apple： 蘋 果 ， 好 吃 。",
             "banana （ 香 蕉 ）"])
        self.assertEqual(cards[0]["a"], "蘋果，好 吃。".replace(" ", ""))
        self.assertNotIn(" ，", cards[0]["a"])
        self.assertNotIn("（ ", cards[1]["q"] + cards[1]["a"])
        self.assertNotIn(" ）", cards[1]["q"] + cards[1]["a"])
    def test_release_note_plain_words(self):
        head = read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words", head)
        self.assertIn("白話", head)
if __name__ == "__main__":
    unittest.main()
