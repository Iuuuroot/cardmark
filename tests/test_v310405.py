"""v3.10.405: quick search + shortcuts in plain words."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
HTML = (ROOT / "mobile/index.html").read_text()

class QuickSearchPlainWords(unittest.TestCase):
    def test_palette_renamed_plain(self):
        self.assertIn('paletteTitle: "快速搜尋"', JS)
        self.assertIn('paletteTitle: "Quick search"', JS)
        self.assertIn('data-i18n="paletteTitle">快速搜尋<', HTML)
        self.assertNotIn("命令面板", JS)
        self.assertNotIn("命令面板", HTML)
    def test_empty_result_next_step(self):
        self.assertIn("清掉搜尋看全部", JS)
        self.assertIn("clear the search to see everything", JS)
        self.assertIn('palettePh: "Search decks, modes or features…"', JS)
    def test_grade_labels_match_buttons(self):
        self.assertIn('shortcut_grade: "評分：不會／有點難／記得／很熟"', JS)
        self.assertIn('shortcut_grade: "Grade Forgot / Shaky / Got it / Easy"', JS)
        self.assertNotIn("再來一次／困難／良好／簡單", JS)
    def test_desktop_ctrl_k_label_honest(self):
        # Desktop Ctrl+K opens card search, not a palette.
        self.assertIn('"shortcut_palette": "快速搜尋卡片"', APP)
        self.assertIn('"shortcut_palette": "Quick-search cards"', APP)
        self.assertNotIn("開啟命令面板", APP)
    def test_no_need_to_memorise(self):
        self.assertIn("空白鍵顯示答案・1–4 評分・? 開這頁・Esc 返回", JS)
        self.assertIn("空白鍵顯示答案・1–4 評分・? 開這頁・Esc 返回", APP)
if __name__ == "__main__":
    unittest.main()
