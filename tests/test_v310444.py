"""v3.10.444: mistake book in plain words.

Shuffle on still announced "weakest first" while the queue
was shuffled (phone + desktop), and desktop mistake-book
practice with a tag filter matched tags exactly, so a
capitalised tag matched nothing while other scopes matched.
The entry/exit rule (wrong collects, one correct keeps it
in, two in a row moves it out; Match misses and unanswered
exam cards do not enter) is now said plainly everywhere.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310444MistakeBook(unittest.TestCase):
    def test_entry_and_exit_rule(self):
        rec = {}
        f.sm2_update(rec, 1)  # wrong: collects
        self.assertTrue(f.in_mistake_book(rec))
        f.sm2_update(rec, 3)  # one correct: still in
        self.assertTrue(f.in_mistake_book(rec))
        f.sm2_update(rec, 1)  # wrong again resets the streak
        f.sm2_update(rec, 3)
        self.assertTrue(f.in_mistake_book(rec))
        f.sm2_update(rec, 3)  # two in a row: out
        self.assertFalse(f.in_mistake_book(rec))

    def test_desktop_mistake_tag_filter_normalises(self):
        state = app.AppState.__new__(app.AppState)
        state.cards = [f.Card("q1", "a1", tags=["Math"]),
                       f.Card("q2", "a2", tags=["y"])]
        state.stats = {}
        state.daily = {}
        for card in state.cards:
            rec = state.stats.setdefault(card.id, {})
            f.sm2_update(rec, 1)
        self.assertEqual(
            [c.question for c in
             state.select("mistakes", tag="math")], ["q1"])
        self.assertEqual(
            [c.question for c in
             state.select("mistakes", tag="# Math ")], ["q1"])

    def test_shuffle_start_message_is_honest(self):
        js = read("mobile", "app.js")
        self.assertIn("mistakesStartedShuffled", js)
        self.assertIn("洗牌開啟，順序已打亂", js)
        self.assertIn(
            'state.shuffle ? "mistakesStartedShuffled"', js)
        desktop = read("flashdrill_app.py")
        self.assertIn("mistakes_started_shuffled", desktop)
        self.assertIn("洗牌開啟，順序已打亂", desktop)
        i = desktop.index("def _start_mistakes")
        self.assertIn("var_shuffle", desktop[i:i + 1400])
        for lang in ("zh", "en"):
            self.assertIn("mistakes_started_shuffled",
                          app.STRINGS[lang])

    def test_plain_entry_exit_copy_both_platforms(self):
        js = read("mobile", "app.js")
        desktop = read("flashdrill_app.py")
        readme = read("README.md")
        for text in (js, desktop, readme):
            self.assertIn("配對配錯、考試沒作答不會進來", text)
            self.assertIn("答對一次還在", text)
        self.assertIn("Match misses and unanswered exam cards "
                      "do not enter", js)
        self.assertIn("Match misses and unanswered exam cards "
                      "do not enter", desktop)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
