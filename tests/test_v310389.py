"""v3.10.389: search/filter/sort plain words, empty-result
guidance by cause, empty-deck export guard (mobile)."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310389(unittest.TestCase):
    def test_sort_labels_say_direction(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        app = read("flashdrill_app.py")
        for text in ("排序：最弱的在前", "排序：最新加入在前",
                     "排序：題目 A→Z", "全部（不篩選）",
                     "還沒學過"):
            self.assertIn(text, js)
            self.assertIn(text, app)
        self.assertIn("排序：最弱的在前", html)
        for old in ("排序：正確率", "全部掌握度"):
            self.assertNotIn(old, js)
            self.assertNotIn(old, app)
            self.assertNotIn(old, html)
    def test_browser_empty_by_cause(self):
        js = read("mobile", "app.js")
        self.assertIn("function browserEmptyKind", js)
        self.assertIn("emptyFilterHint", js)
        self.assertGreaterEqual(js.count("emptyFilterHint"), 3)
        self.assertIn("browserEmptyKind(\n        state.cards.length", js)
        app = read("flashdrill_app.py")
        for key in ("browser_empty_filter", "browser_empty_deck"):
            self.assertGreaterEqual(app.count(key), 3, key)
    def test_empty_deck_export_guard_mobile(self):
        js = read("mobile", "app.js")
        self.assertEqual(js.count('toast(t("exportEmptyDeck"))'), 4)  # +print v406
        self.assertGreaterEqual(js.count("exportEmptyDeck"), 5)
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
if __name__ == "__main__":
    unittest.main()
