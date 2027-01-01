"""v3.10.659: notes/PDF text study-guide split."""
import json, pathlib, unittest
import flashdrill as fd
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V659(unittest.TestCase):
    def test_version(self):
        v = json.loads(read("package.json"))["version"]
        self.assertTrue(v.startswith("3.10."))
        self.assertIn(f'app_version: "{v}"', read("mobile/app.js"))
        self.assertTrue(read("CHANGELOG.md").split("## [")[1].startswith(v + "]"))
    def test_notes_split(self):
        cards, skipped = fd.text_to_cards(
            "# 生物\n光合作用是指植物利用陽光製造養分。\n"
            "apple - 蘋果\n## 物理\n"
            "Energy means the ability to do work.")
        self.assertEqual([(c.question, c.tags) for c in cards],
            [("光合作用", ["生物"]), ("apple", ["生物"]),
             ("Energy", ["物理"])])
        self.assertEqual(skipped, 0)
    def test_mobile_mirror(self):
        js = read("mobile/app.js")
        for k in ["sectionTags", "是指", "PDF 文字", "不連網、不上傳"]:
            self.assertIn(k, js)
if __name__ == "__main__":
    unittest.main()
