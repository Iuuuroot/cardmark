"""Deck covers re-checked: a cover written the way it
reads is the same cover.

Only the exact color/icon fields and id values were
read, so Color/Icon, colour/glyph, 顏色/圖示, the labels
the picker shows, the hex or the emoji restored back at
the derived default; one chosen half dropped wholesale,
setting one half cleared the cover, and the phone could
not find a cover stored under a look-alike key.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class CoverAliasFields(unittest.TestCase):
    def test_look_alike_fields_read(self):
        cleaned = f.clean_deck_covers({
            "a": {"Color": "sky", "Icon": "star"},
            "b": {"colour": "rose", "glyph": "moon"},
            "c": {"ｃｏｌｏｒ": "mint", "ｉｃｏｎ": "book"},
            "d": {"顏色": "amber", "圖示": "flame"},
            "e": {"cover_color": "teal",
                  "cover_icon": "globe"},
        })
        self.assertEqual(cleaned, {
            "a": {"color": "sky", "icon": "star"},
            "b": {"color": "rose", "icon": "moon"},
            "c": {"color": "mint", "icon": "book"},
            "d": {"color": "amber", "icon": "flame"},
            "e": {"color": "teal", "icon": "globe"}})

    def test_canonical_wins_junk_falls_through(self):
        cleaned = f.clean_deck_covers({
            "a": {"color": "sky", "Color": "rose",
                  "icon": "star", "Icon": "moon"},
            "b": {"color": "junk", "colour": "rose",
                  "icon": "", "glyph": "moon"},
        })
        self.assertEqual(cleaned["a"],
                         {"color": "sky", "icon": "star"})
        self.assertEqual(cleaned["b"],
                         {"color": "rose", "icon": "moon"})


class CoverDisplayValues(unittest.TestCase):
    def test_labels_hex_emoji_read(self):
        cleaned = f.clean_deck_covers({
            "a": {"color": "天空藍", "icon": "星星"},
            "b": {"color": "Sky blue", "icon": "Star"},
            "c": {"color": "#3B82F6", "icon": "⭐"},
            "d": {"color": "3b82f6", "icon": "🌙️"},
            "e": {"color": "墨黑", "icon": "📚"},
        })
        self.assertEqual(cleaned["a"],
                         {"color": "sky", "icon": "star"})
        self.assertEqual(cleaned["b"], cleaned["a"])
        self.assertEqual(cleaned["c"], cleaned["a"])
        self.assertEqual(cleaned["d"],
                         {"color": "sky", "icon": "moon"})
        self.assertEqual(cleaned["e"],
                         {"color": "ink", "icon": "book"})

    def test_every_label_round_trips(self):
        for name, pair in f.DECK_COVER_COLOR_LABELS.items():
            self.assertEqual(f._cover_color_id(pair[0]), name)
            self.assertEqual(f._cover_color_id(pair[1]), name)
            self.assertEqual(
                f._cover_color_id(
                    dict(f.DECK_COVER_COLORS)[name]), name)
        for name, pair in f.DECK_COVER_ICON_LABELS.items():
            self.assertEqual(f._cover_icon_id(pair[0]), name)
            self.assertEqual(f._cover_icon_id(pair[1]), name)
        # Glyph ink and spoken labels resolve the same way.
        self.assertEqual(f.deck_cover_glyph_color("墨黑"),
                         "#ffffff")
        self.assertEqual(
            f.deck_cover_glyph_color("#1C1C1E"), "#ffffff")
        self.assertEqual(
            f.deck_cover_label("color", "天空藍", "en"),
            "Sky blue")
        self.assertEqual(
            f.deck_cover_label("icon", "⭐", "zh"), "星星")
        self.assertEqual(f._cover_color_id("junk"), "")
        self.assertEqual(f._cover_icon_id("junk"), "")


class CoverOneHalfSticks(unittest.TestCase):
    def test_partial_cover_keeps_chosen_half(self):
        default = f.deck_cover_for({}, "deck-1")
        got = f.clean_deck_cover({"color": "sky"}, "deck-1")
        self.assertTrue(got["custom"])
        self.assertEqual(got["color"], "sky")
        self.assertEqual(got["icon"], default["icon"])
        got = f.clean_deck_cover(
            {"color": "junk", "icon": "star"}, "deck-1")
        self.assertTrue(got["custom"])
        self.assertEqual(got["icon"], "star")
        self.assertEqual(got["color"], default["color"])
        cleaned = f.clean_deck_covers(
            {"deck-1": {"color": "sky"}})
        self.assertEqual(
            cleaned["deck-1"],
            {"color": "sky", "icon": default["icon"]})
        # Both halves junk still drops to the default.
        self.assertEqual(f.clean_deck_covers(
            {"x": {"color": "junk", "icon": "junk"}}), {})
        self.assertFalse(f.clean_deck_cover(
            {"color": "junk"}, "deck-1")["custom"])

    def test_setting_one_half_keeps_the_other(self):
        covers = {"d1": {"color": "sky", "icon": "star"}}
        self.assertEqual(
            f.set_deck_cover(covers, "d1", color="rose"),
            {"d1": {"color": "rose", "icon": "star"}})
        self.assertEqual(
            f.set_deck_cover(covers, "d1", icon="moon"),
            {"d1": {"color": "sky", "icon": "moon"}})
        self.assertEqual(
            f.set_deck_cover(covers, "d1",
                             color="天空藍"),
            {"d1": {"color": "sky", "icon": "star"}})
        # Both empty still clears (the reset button).
        self.assertEqual(
            f.set_deck_cover(covers, "d1", None, None), {})
        self.assertEqual(
            f.set_deck_cover(covers, "d1", "junk", "junk"),
            {})

    def test_string_and_pair_shapes_read(self):
        cleaned = f.clean_deck_covers({
            "a": "sky/star",
            "b": ["rose", "moon"],
            "c": "star:sky",
            "d": "天空藍",
            "e": "junk",
        })
        self.assertEqual(cleaned["a"],
                         {"color": "sky", "icon": "star"})
        self.assertEqual(cleaned["b"],
                         {"color": "rose", "icon": "moon"})
        self.assertEqual(cleaned["c"], cleaned["a"])
        self.assertEqual(cleaned["d"]["color"], "sky")
        self.assertNotIn("e", cleaned)


class MobileMirror(unittest.TestCase):
    def test_mobile_covers(self):
        code = (
            "const m=require(__APP__);"
            "const cleaned=m.cleanDeckCovers({"
            "a:{Color:'sky',Icon:'star'},"
            "b:{'顏色':'天空藍','圖示':'星星'},"
            "c:{color:'#3B82F6',icon:'⭐'},"
            "d:{color:'sky'},"
            "e:'rose/moon',"
            "f:{color:'junk',icon:'junk'}});"
            "const one=m.setDeckCover(cleaned,'a',"
            "null,'moon');"
            "const cleared=m.setDeckCover(cleaned,'a',"
            "null,null);"
            "const look=m.deckCoverFor("
            "{' deck ':{color:'sky',icon:'star'}},'deck');"
            "console.log(JSON.stringify([cleaned,one.a,"
            "cleared,look,m.deckCoverGlyphColor('墨黑'),"
            "m.coverPair('Sky blue')])) ;"
        ).replace("__APP__",
                  json.dumps(str(ROOT / "mobile" / "app.js")))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        cleaned, one, cleared, look, glyph, pair = \
            json.loads(out.stdout)
        self.assertEqual(cleaned["a"],
                         {"color": "sky", "icon": "star"})
        self.assertEqual(cleaned["b"], cleaned["a"])
        self.assertEqual(cleaned["c"], cleaned["a"])
        self.assertEqual(cleaned["d"]["color"], "sky")
        self.assertEqual(cleaned["e"],
                         {"color": "rose", "icon": "moon"})
        self.assertNotIn("f", cleaned)
        self.assertEqual(one, {"color": "sky",
                               "icon": "moon"})
        self.assertNotIn("a", cleared)
        self.assertTrue(look["custom"])
        self.assertEqual(look["color"], "sky")
        self.assertEqual(glyph, "#ffffff")
        self.assertEqual(pair, ["sky", ""])

    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^\d+\.\d+\.\d+$")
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
