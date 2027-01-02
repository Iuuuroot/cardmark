"""v3.10.490: Stars re-checked, look-alike star spellings
are the same star.

A star written favourite/starred/star, Favorite, or with
a full-width key — or a value in full-width "ｔｒｕｅ" /
"１" — sat as an unknown extra field while every starred
surface read only "favorite", so the card showed
unstarred and sat out starred practice, and un-starring
deleted only "favorite" so the alias resurrected the
star on the next clean.  Desktop also truncated a
restored list of 50 favourite decks to 20 when starring
one more, and editing a card starred it when its stored
favorite was the string "false".
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARD = f.Card("q", "a")
OTHER = f.Card("x", "y")


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310490Stars(unittest.TestCase):
    def test_alias_keys_are_the_same_star(self):
        for key in ("favorite", "favourite", "starred",
                    "star", "Favorite", "FAVOURITE",
                    "ｆａｖｏｒｉｔｅ", " favorite ",
                    "fav\u200borite"):
            stats = {CARD.id: {key: True}}
            self.assertTrue(f.is_favorite(stats, CARD), key)
            self.assertEqual(
                f.starred_cards([CARD, OTHER], stats),
                [CARD], key)
            self.assertEqual(
                f.practice_scope_cards(
                    [CARD, OTHER], stats, "favorites"),
                [CARD], key)
            self.assertEqual(
                f.starred_summary([CARD, OTHER], stats)
                ["starred"], 1, key)
            self.assertEqual(
                f.dashboard_stats([CARD], stats)["favorites"],
                1, key)
        # An unknown look-alike is not a star.
        for key in ("favorites", "fav", "starred_at"):
            self.assertFalse(
                f.is_favorite({CARD.id: {key: True}}, CARD),
                key)

    def test_fullwidth_bool_values(self):
        for value in ("ｔｒｕｅ", "１", "ｙｅｓ", "ｏｎ",
                      "tr\u200bue", "١"):
            self.assertTrue(f._clean_bool(value), value)
            self.assertTrue(f.is_favorite(
                {CARD.id: {"favorite": value}}, CARD), value)
        for value in ("ｆａｌｓｅ", "０", "ｏｆｆ", "ｎｏ",
                      "false", "off", 0, None, []):
            self.assertFalse(f._clean_bool(value), value)

    def test_clean_canonicalises_and_unstar_sticks(self):
        # Fast path and slow path (junk field forces slow).
        for rec in ({"starred": True, "right": 1},
                    {"favourite": "１", "right": "junk"},
                    {"favorite": False, "star": True},
                    {"favorite": "false", "right": 1}):
            cleaned = f._clean_record(dict(rec))
            starred = bool(rec.get("starred")
                           or rec.get("favourite")
                           or rec.get("star"))
            if starred:
                self.assertEqual(
                    cleaned.get("favorite"), True, rec)
            else:
                self.assertNotIn("favorite", cleaned, rec)
            for key in cleaned:
                self.assertFalse(
                    f._is_favorite_key(key)
                    and key != "favorite", (rec, key))
        # Un-starring removes every spelling: no resurrection.
        stats = {CARD.id: {"starred": True,
                           "favourite": True}}
        self.assertTrue(f.is_favorite(stats, CARD))
        f.set_favorite(stats, CARD, False)
        self.assertFalse(f.is_favorite(stats, CARD))
        self.assertFalse(f._record_favorite(
            f._clean_record(stats[CARD.id])))
        f.set_favorite(stats, CARD, True)
        self.assertEqual(
            [k for k in stats[CARD.id]
             if f._is_favorite_key(k)], ["favorite"])

    def test_merge_or_and_three_way(self):
        # Backup merge: alias on the weaker record still ORs.
        stats, _, _ = f.merge_backup(
            {CARD.id: {"right": 9, "question": "q",
                       "answer": "a"}},
            {}, {"stats": {CARD.id: {
                "right": 1, "starred": True,
                "question": "q", "answer": "a"}},
                "daily": {}, "settings": {}, "decks": []})
        self.assertTrue(f._record_favorite(stats[CARD.id]))
        # External three-way: un-star via alias removal wins
        # over a file record that merely graded more.
        base = {CARD.id: {"right": 1, "starred": True}}
        local = {CARD.id: {"right": 1}}
        file_ = {CARD.id: {"right": 5, "starred": True}}
        merged, _ = f.merge_stats_external(
            local, {}, file_, {}, base, {})
        self.assertFalse(
            f._record_favorite(merged[CARD.id]))
        # Deck star alias heals in backup decks.
        decks = f._clean_backup_decks([
            {"name": "d", "favourite": "１", "cards": []},
            {"name": "e", "favorite": "false", "cards": []}])
        self.assertEqual([d["favorite"] for d in decks],
                         [True, False])

    def test_desktop_wiring(self):
        app = read("flashdrill_app.py")
        # Edit migration must not truthiness-star "false".
        self.assertIn("migrate_stats_after_edit", app)
        core = read("flashdrill.py")
        self.assertIn("_record_favorite(old_rec)", core)
        self.assertNotIn('old_rec.get("favorite")', app)
        self.assertNotIn('rec.get("favorite")', app)
        self.assertIn(
            "flashdrill._record_favorite(deck)", app)
        # Starring one deck must not truncate 50 -> 20.
        self.assertIn(
            'self.settings["favorite_decks"] = favs[:50]',
            app)
        self.assertNotIn("favs[:20]", app)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const card = { q: "q", a: "a", tags: [], hint: "" };
const id = m.cardId(card);
for (const key of ["favourite", "starred", "star",
                   "Favorite", "ｆａｖｏｒｉｔｅ"]) {
  const stats = { [id]: { [key]: true } };
  if (!m.recordFavorite(stats[id])) throw new Error(key);
  if (m.starredCards([card], stats).length !== 1)
    throw new Error("starredCards " + key);
  if (m.practiceScopeCards([card], stats, "favorites")
        .length !== 1) throw new Error("scope " + key);
  if (m.starredSummary([card], stats).starred !== 1)
    throw new Error("summary " + key);
  const cleaned = m.cleanStats(stats)[id];
  if (cleaned.favorite !== true ||
      Object.keys(cleaned).some(
        (k) => k !== "favorite" &&
               ["favourite", "starred", "star"]
                 .includes(k.toLowerCase())))
    throw new Error("clean " + key + " " +
                    JSON.stringify(cleaned));
}
for (const v of ["ｔｒｕｅ", "１", "ｙｅｓ", "ｏｎ"])
  if (!m.cleanBool(v)) throw new Error("bool " + v);
for (const v of ["ｆａｌｓｅ", "０", "ｏｆｆ", "false"])
  if (m.cleanBool(v)) throw new Error("bool " + v);
if (m.cleanDeck({ name: "d", favourite: "１",
                  cards: [] }).favorite !== true)
  throw new Error("deck alias");
if (m.cleanDeck({ name: "d", favorite: "false",
                  cards: [] }).favorite !== false)
  throw new Error("deck false");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)
        js = read("mobile", "app.js")
        # Toggle/display read the alias-aware star and
        # un-starring pops every spelling.
        self.assertIn("const wasStarred = recordFavorite(rec);",
                      js)
        self.assertIn("popFavoriteKeys(rec);", js)
        self.assertIn("const wasStarred = recordFavorite(d);",
                      js)
        self.assertIn(
            "const wasStarred = recordFavorite(deck);", js)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
