"""v3.10.408: mistake book in plain words."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
README = (ROOT / "README.md").read_text()

class MistakeBookPlainWords(unittest.TestCase):
    def test_how_cards_leave_is_said(self):
        # start, empty book and hint all name the exit rule
        self.assertIn("連續答對兩次就離開錯題本", JS)
        self.assertIn("連續答對兩次，就會離開錯題本", JS)
        self.assertIn("連續答對兩次就會離開錯題本", APP)
        self.assertIn("two correct in a row moves a card out", JS)
        self.assertIn("two correct in a row moves a card out", APP)
    def test_missed_scope_no_longer_reads_like_mistake_book(self):
        self.assertIn('missed: "錯多於對"', JS)
        self.assertIn('data-i18n="missed">錯多於對<', HTML)
        self.assertIn('"mode_missed": "錯多於對"', APP)
        self.assertIn("錯多於對", README)
        self.assertIn("歷來答錯次數不少於答對", JS)
        self.assertIn("歷來答錯次數不少於答對", APP)
    def test_mobile_empty_scope_toast_gives_next_step(self):
        i = JS.index("function scopeEmptyToast()")
        block = JS[i:i+500]
        self.assertIn("spec.hintKey", block)
    def test_desktop_empty_scopes_name_themselves(self):
        for key in ("missed_empty", "leeches_empty", "due_empty"):
            self.assertEqual(APP.count(f'"{key}":'), 2, key)
        i = APP.index("def _flash_scope_empty")
        block = APP[i:i+700]
        for key in ("mistakes_empty", "missed_empty",
                    "leeches_empty", "due_empty"):
            self.assertIn(key, block)
if __name__ == "__main__":
    unittest.main()
