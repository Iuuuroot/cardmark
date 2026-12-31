"""v3.10.398: big-deck browser performance.

Desktop accuracy/due sorts decorate once (no per-card key
function, no unused reps read, shared due strings parsed
once per distinct value); neither browser pipeline copies
the whole deck between search/filter/sort when nothing is
filtered; mobile cardAccuracy heals right once.  Order and
junk healing must be exactly as before.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def card(q):
    return f.Card(q, "a-" + q)


class V310398SortOrder(unittest.TestCase):
    def setUp(self):
        self.cards = [card(q) for q in
                      ("weak", "strong", "new", "junk", "mid",
                       "also-new")]
        self.stats = {
            self.cards[0].id: {"right": 1, "wrong": 3,
                               "due": "2026-12-30"},
            self.cards[1].id: {"right": 9, "wrong": 1,
                               "due": "2027-01-05"},
            # new: no record at all
            self.cards[3].id: {"right": "junk", "wrong": -5,
                               "due": "not-a-date"},
            self.cards[4].id: {"right": 1, "wrong": 1,
                               "due": "20261230"},
            self.cards[5].id: {"right": 0, "wrong": 0,
                               "due": None},
        }

    def test_accuracy_order_and_junk_healing(self):
        got = [c.question for c in f.sort_cards(
            self.cards, self.stats, "accuracy")]
        # weakest first; unreviewed/junk-count cards last in
        # deck order (new, junk, also-new).
        self.assertEqual(
            got, ["weak", "mid", "strong",
                  "new", "junk", "also-new"])

    def test_due_order_shared_and_junk_dates(self):
        got = [c.question for c in f.sort_cards(
            self.cards, self.stats, "due")]
        # new/junk-due first in deck order, then earliest
        # parsed day (both spellings of 2026-12-30 tie in
        # deck order), then the later date.
        self.assertEqual(
            got, ["new", "junk", "also-new",
                  "weak", "mid", "strong"])

    def test_sort_does_not_mutate_input(self):
        before = list(self.cards)
        for sort in ("accuracy", "due", "question", "added"):
            f.sort_cards(self.cards, self.stats, sort)
        self.assertEqual(self.cards, before)

    def test_junk_containers_still_heal(self):
        self.assertEqual(f.sort_cards(None, None, "due"), [])
        self.assertEqual(
            len(f.sort_cards([None, "junk", self.cards[0]],
                             {"x": "junk"}, "accuracy")), 1)


class V310398Pipeline(unittest.TestCase):
    def test_desktop_browser_skips_noop_filter_copy(self):
        app = read("flashdrill_app.py")
        self.assertIn(
            "if mastery in flashdrill.MASTERY_BUCKETS:", app)

    def test_mobile_browser_skips_noop_copies(self):
        js = read("mobile", "app.js")
        self.assertIn("!searchQueryBlank(browserQuery)", js)
        self.assertIn("const filtered = browserMastery", js)
        self.assertIn('const right = recordCount(rec, "right");', js)
        self.assertNotIn(
            "return total ? recordCount(rec, \"right\") / total", js)

    def test_version_consistent(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        for parts in (("package.json",), ("pyproject.toml",),
                      ("mobile", "sw.js"),
                      ("mobile", "app.js")):
            self.assertIn(f.__version__, read(*parts))
        self.assertIn(f"[{f.__version__}]",
                      read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
