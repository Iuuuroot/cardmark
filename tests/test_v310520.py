"""v3.10.520: tags re-checked, any spelling/shape counts.

Only a list under the exact "tags" spelling was read, so
tags as one string, a {food: true} map, or under
tag/標籤/labels dropped wholesale on backup/share/Gemini
restore, and desktop kept Food/food/ＦＯＯＤ as three tags
with split counts beside the phone's one.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


def backup_tags(tags, key="tags"):
    decks = f._clean_backup_decks(
        [{"name": "D", "cards": [{"q": "q", "a": "a", key: tags}]}])
    return decks[0]["cards"][0]["tags"]


class TagShapes(unittest.TestCase):
    def test_string_map_and_member_objects(self):
        self.assertEqual(backup_tags("food bar"), ["bar", "food"])
        self.assertEqual(
            backup_tags({"food": True, "bar": False}), ["food"])
        self.assertEqual(
            backup_tags([{"name": "food"}, ["bar"]]),
            ["food", "bar"])

    def test_alias_keys_and_blank_fallthrough(self):
        self.assertEqual(backup_tags(["food"], "tag"), ["food"])
        self.assertEqual(backup_tags("food", "標籤"), ["food"])
        self.assertEqual(
            f._card_tags({"tags": [], "labels": ["food"]}),
            ["food"])
        self.assertEqual(
            f._card_tags({"tags": ["food"], "tag": ["bar"]}),
            ["food"])

    def test_desktop_backup_canonical_dedupe(self):
        self.assertEqual(
            backup_tags(["Food", "food", "ＦＯＯＤ", "#bar"]),
            ["food", "bar"])

    def test_share_and_gemini(self):
        self.assertEqual(
            f._share_card_fields(
                {"q": "q", "a": "a", "標籤": "Food food"})["tags"],
            ["food"])
        rows = app.parse_gemini_cards(
            '[{"q":"q","a":"a","labels":"Food food bar"}]')
        self.assertEqual(rows[0]["tags"], ["bar", "food"])

    def test_counts_once_per_card(self):
        report = f.stats_report(
            [f.Card("q", "a", tags=["Food", "food"]),
             f.Card("q2", "a", tags=["ＦＯＯＤ"])], {})
        self.assertIn("#food: 2", report)
        self.assertNotIn("#Food", report)

    def test_mobile_mirror(self):
        self.assertIn("function tagList(value, limit)", JS)
        self.assertIn("function cardTagList(rec, limit)", JS)
        self.assertIn("const tags = cardTagList(raw);", JS)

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
