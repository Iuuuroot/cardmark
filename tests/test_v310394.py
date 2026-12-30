"""v3.10.394: home hierarchy + deck-list plain words.

Deck rows say cards + how many to review today (or that
there is nothing to review), empty decks guide the next
step instead of a wall of zeros, mastery reads
not-started/learning/learned, and the masthead drops the
SM-2 jargon.  Desktop deck/folder rows had kept the old
"到期" wording after mobile changed, and the folder-edit
row dropped its card count after the first tap.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310394(unittest.TestCase):
    def test_deck_meta_plain_words_both_platforms(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        for text in ("今天要複習 {due} 張", "今天不用複習",
                     "還沒有卡，先新增或匯入",
                     "還沒學 {unseen}", "已學會 {mastered}",
                     "熟練度 {percent}%"):
            self.assertIn(text, js)
            self.assertIn(text, app)
        # The old jargon is gone from user-facing strings.
        for text in (js, app):
            self.assertNotIn("到期 {due}", text)
            self.assertNotIn("未學 {unseen}", text)
            self.assertNotIn("已掌握 {mastered}", text)
        # Empty / nothing-due variants are actually chosen.
        self.assertIn("function deckMetaText(cards, due)", js)
        self.assertIn("function folderMetaText(decks, cards, due)",
                      js)
        self.assertIn("def _deck_meta_text(self, cards", app)
        self.assertIn("def _folder_meta_text(self, decks", app)
        self.assertIn('"deck_meta_none"', app)
        self.assertIn('"deck_meta_empty"', app)

    def test_empty_deck_no_zero_wall(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        self.assertIn("if (!mastery || !mastery.total) return \"\";",
                      js)
        self.assertIn('if not mastery or not mastery.get("total"):',
                      app)
        css = read("mobile", "style.css")
        self.assertIn(".deck-item-meta:empty,.deck-check:empty",
                      css)

    def test_masthead_no_sm2_jargon(self):
        self.assertNotIn("FLASHCARDS · SM-2",
                         read("mobile", "index.html"))
        self.assertNotIn('letterspace("Flashcards · SM-2")',
                         read("flashdrill_app.py"))

    def test_desktop_folder_edit_toggle_keeps_count(self):
        app = read("flashdrill_app.py")
        self.assertIn("meta_suffix = ", app)
        self.assertIn("suffix=meta_suffix", app)

    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))


if __name__ == "__main__":
    unittest.main()
