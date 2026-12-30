"""v3.10.388: stats/empty-state plain next-step guidance."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310388(unittest.TestCase):
    def test_scope_empty_states_own_next_step(self):
        js = read("mobile", "app.js")
        for kind in ("due", "missed", "leeches"):
            self.assertIn(f"{kind}: {{ icon:", js)
        for key in ("emptyDueTitle", "emptyDueHint",
                    "emptyMissedTitle", "emptyLeechesTitle",
                    "emptyFavoritesHint", "emptyMistakesHint",
                    "statsEmptyNoCardsHint", "statsAllClear"):
            self.assertGreaterEqual(js.count(key), 2, key)  # zh + en
        self.assertIn("今天要複習的都清完了", js)
        self.assertIn("emptyKindForScope(state.mode", js)
        # cleared scopes must not reuse the add-cards hint
        self.assertNotIn('favorites: { icon: "star", titleKey: '
                         '"starredEmpty",\n               hintKey: '
                         '"emptyScopeHint" }', js)
    def test_stats_empty_hierarchy(self):
        js = read("mobile", "app.js")
        css = read("mobile", "style.css")
        self.assertIn("stats-is-empty", js)
        self.assertIn("#stats-page.stats-is-empty .stats-metrics",
                      css)
        self.assertIn("unseenCards", js)
        app = read("flashdrill_app.py")
        self.assertIn("stats_empty_no_cards", app)
        self.assertIn('if not data["total_reviewed"]:', app)
        self.assertIn("未來 14 天要複習", app)
    def test_no_leech_jargon_en(self):
        self.assertNotIn('leeches: "Leeches"', read("mobile", "app.js"))
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
