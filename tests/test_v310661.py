"""v3.10.661: website downloads one verified version;
on-device OCR joins split CJK and drops duplicates."""
import json, pathlib, re, unittest
import flashdrill
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V661(unittest.TestCase):
    def test_docs_single_version_not_ahead(self):
        cur = json.loads(read("package.json"))["version"]
        vers = set(re.findall(r"3\.10\.\d+", read("docs/index.html")))
        self.assertEqual(len(vers), 1)
        doc_v = vers.pop()
        self.assertLessEqual(int(doc_v.split(".")[-1]),
                             int(cur.split(".")[-1]))
        self.assertIn(f"releases/download/v{doc_v}/",
                      read("docs/index.html"))
    def test_ocr_cjk_join_and_dedupe(self):
        cards = flashdrill.ocr_text_cards(
            ["apple 蘋 果", "Q: apple", "A: 蘋果",
             "banana: 香 蕉"])
        self.assertEqual([(c["q"], c["a"]) for c in cards],
                         [("apple", "蘋果"), ("banana", "香蕉")])
    def test_release_note_plain_words(self):
        head = read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words", head)
        self.assertIn("白話", head)
if __name__ == "__main__":
    unittest.main()
