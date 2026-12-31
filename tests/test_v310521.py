"""v3.10.521: starred re-checked, the star written the
way it reads is the same star.

A star under 收藏 / favorited / is_favorite, or valued
"★" / 收藏, sat as an unknown extra beside
favorite/starred/star (v3.10.490) and showed unstarred;
the starred scope written 收藏/starred healed to "all";
starred decks under 收藏牌組, as one name or a map,
dropped on restore.  "☆" / 未收藏 stay unstarred.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class StarKeysAndValues(unittest.TestCase):
    def test_readable_keys_count(self):
        for rec in ({"收藏": True}, {"favorited": True},
                    {"is_favorite": True},
                    {"isFavorite": True},
                    {"is favourite": True},
                    {"Ｆａｖｏｒｉｔｅｄ": True}):
            self.assertTrue(f._record_favorite(rec), rec)
            self.assertEqual(
                f._clean_record(rec).get("favorite"), True)

    def test_readable_values_count(self):
        for value in ("★", "收藏", "starred", "favorite"):
            self.assertTrue(
                f._record_favorite({"favorite": value}), value)
        for value in ("☆", "未收藏", "false", ""):
            self.assertFalse(
                f._record_favorite({"favorite": value}), value)

    def test_unstar_removes_every_spelling(self):
        card = f.Card("q", "a")
        stats = {card.id: {"收藏": "★", "is_favorite": True}}
        self.assertTrue(f.is_favorite(stats, card))
        f.set_favorite(stats, card, False)
        self.assertFalse(f.is_favorite(stats, card))
        self.assertFalse(any(
            f._is_favorite_key(k) for k in stats[card.id]))


class StarredScope(unittest.TestCase):
    def test_scope_aliases(self):
        for scope in ("favorite", "favourite", "favourites",
                      "starred", "收藏", "收藏專練",
                      "Favorites", "ｆａｖｏｒｉｔｅｓ"):
            self.assertEqual(f.clean_scope(scope), "favorites")
        self.assertEqual(f.clean_scope("junk"), "all")
        self.assertEqual(f.clean_scope(None), "all")
        self.assertEqual(f.clean_scope("due"), "due")

    def test_scope_cards_use_alias(self):
        cards = [f.Card("q", "a"), f.Card("q2", "a2")]
        stats = {cards[0].id: {"收藏": "★"}}
        got = f.practice_scope_cards(cards, stats, "收藏專練")
        self.assertEqual([c.question for c in got], ["q"])

    def test_resume_scope_heals_but_junk_rejects(self):
        base = {"v": app.SESSION_RESUME_VERSION,
                "saved_at": 1_700_000_000,
                "deck_paths": ["/d.md"], "tag": None,
                "shuffle": False, "reverse": False,
                "type_mode": False,
                "card_ids": ["0" * 16], "index": 0,
                "reviewed": 0, "correct": 0, "skipped": 0,
                "streak": 0, "best_streak": 0,
                "grade_counts": {}, "graded": []}
        healed = app.clean_session_resume(
            {**base, "scope": "收藏"},
            now=1_700_000_100)
        self.assertEqual(healed["scope"], "favorites")
        self.assertIsNone(app.clean_session_resume(
            {**base, "scope": "junk"}, now=1_700_000_100))


class StarredDecksSetting(unittest.TestCase):
    def test_alias_keys_and_shapes(self):
        self.assertEqual(
            f.canonical_settings({"收藏牌組": "/a.md"}),
            {"favorite_decks": ["/a.md"]})
        self.assertEqual(
            f.canonical_settings(
                {"starred_decks": {"/a": True, "/b": False}}),
            {"favorite_decks": ["/a"]})
        self.assertEqual(
            f.canonical_settings(
                {"favourite_decks": ["/a", "/b"]}),
            {"favorite_decks": ["/a", "/b"]})
        # Canonical spelling wins over an alias twin.
        self.assertEqual(
            f.canonical_settings(
                {"favorite_decks": ["/a"], "收藏牌組": "/b"}),
            {"favorite_decks": ["/a"]})


class MobileMirror(unittest.TestCase):
    def test_mobile_wiring(self):
        self.assertIn("function starValue(value)", JS)
        self.assertIn('"isfavourite", "收藏"', JS)
        self.assertIn("isFavoriteKey(key))) {", JS)
        self.assertIn('"starred", "收藏", "收藏專練"]', JS)
        self.assertIn('"收藏牌組"', JS)

    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
