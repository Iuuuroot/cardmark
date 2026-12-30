"""v3.10.407: tags / starred cards in plain words."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
README = (ROOT / "README.md").read_text()

class TagsStarPlainWords(unittest.TestCase):
    def test_tag_box_explains_purpose(self):
        self.assertIn("標籤（可留空，空格或逗號分隔；之後搜 #標籤 找卡）", JS)
        self.assertIn("search #tag later", JS)
        self.assertIn("之後搜 #標籤", APP)
    def test_bulk_done_says_what_happened(self):
        self.assertIn('t("bulkFavDone"', JS)
        self.assertIn('t("bulkTagDone"', JS)
        self.assertIn('"bulk_fav_done"', APP)
        self.assertIn('"bulk_tag_done"', APP)
        self.assertIn("選「收藏」範圍就只練這些", JS)
        self.assertIn("搜尋 #標籤 就找得到", APP)
    def test_desktop_bulk_no_longer_silent(self):
        i = APP.index("def bulk_favorite():")
        block = APP[i:i+900]
        self.assertIn('self._t("select_first")', block)
        j = APP.index("def bulk_tag():")
        block = APP[j:j+900]
        self.assertIn('self._t("select_first")', block)
        self.assertIn('self._t("tag_first")', block)
    def test_starred_wording_matches_mobile(self):
        for text in (JS, APP, README):
            self.assertNotIn("星號", text)
        self.assertIn('"starred_practice": "收藏專練"', APP)
        self.assertIn("練習時點星星收藏幾張", JS)
        self.assertIn("練習時點星星收藏幾張", APP)
if __name__ == "__main__":
    unittest.main()
