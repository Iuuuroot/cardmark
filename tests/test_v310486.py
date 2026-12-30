"""v3.10.486: Deck covers re-checked, the cover icon is
readable and the newest cover sticks.

The phone drew every cover glyph white — 2.0-2.8:1 on
amber/mint/teal/coral, washed out next to the desktop's
ink on light fills.  Picking a 201st custom cover stored
201 entries that the next clean cut back to the first
200, silently losing the cover just picked (desktop at
once, phone on reload); a desktop backup merge let a
full incoming map eat the cap and dropped every
local-only cover.  Stored look-alike colour/icon
spellings (" Sky ", full-width) dropped the custom
cover, lookup did not use the cleaned key spelling,
repeated spellings of one deck ate cap slots on the
phone, and emoji keys were cut by UTF-16 units.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _lum(hex_color):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _contrast(x, y):
    hi, lo = sorted((_lum(x), _lum(y)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class V310486Covers(unittest.TestCase):
    def test_glyph_ink_readable_on_every_cover(self):
        for name, hex_value in f.DECK_COVER_COLORS:
            fg = f.deck_cover_glyph_color(name)
            self.assertGreaterEqual(
                _contrast(fg, hex_value), 4.4, name)
            got = f.clean_deck_cover(
                {"color": name, "icon": "star"}, "deck-1")
            self.assertEqual(got["glyph_color"], fg)
        self.assertEqual(f.deck_cover_glyph_color("ink"),
                         "#ffffff")
        self.assertEqual(f.deck_cover_glyph_color("amber"),
                         "#111111")
        # The phone applies the glyph colour everywhere a
        # cover paints (header, deck row, today, preview).
        js = read("mobile", "app.js")
        self.assertIn("deckCoverGlyphColor", js)
        self.assertIn("activeCover.glyphColor", js)
        self.assertIn("coverBtn.style.color = cover.glyphColor",
                      js)
        self.assertIn("deckCoverGlyphColor(coverEditing.color)",
                      js)

    def test_newest_cover_sticks_at_cap(self):
        full = {f"d{i}": {"color": "sky", "icon": "star"}
                for i in range(f.DECK_COVER_MAX)}
        newest = f.set_deck_cover(full, "new", "rose", "moon")
        self.assertEqual(len(newest), f.DECK_COVER_MAX)
        self.assertEqual(newest["new"],
                         {"color": "rose", "icon": "moon"})
        self.assertNotIn("d0", newest)  # oldest makes room
        self.assertTrue(
            f.deck_cover_for(newest, "new")["custom"])
        # Updating a kept cover at the cap evicts nobody.
        again = f.set_deck_cover(newest, "d1", "mint", "book")
        self.assertEqual(len(again), f.DECK_COVER_MAX)
        self.assertIn("new", again)
        self.assertEqual(again["d1"],
                         {"color": "mint", "icon": "book"})

    def test_desktop_merge_local_covers_first(self):
        # Incoming-first ate the cap and dropped every
        # local-only cover on the clean after restore.
        app = read("flashdrill_app.py")
        block = app[app.index('key == "deck_covers"'):]
        block = block[:block.index('key == "favorite_decks"')]
        self.assertLess(
            block.index('self.settings.get("deck_covers")'),
            block.index("settings[key]"))
        self.assertIn("covers.setdefault(cover_key, cover)",
                      block)
        self.assertIn(
            "flashdrill.clean_deck_covers(covers)", block)

    def test_lookalike_spellings_heal(self):
        self.assertEqual(
            f.clean_deck_covers(
                {" deck ": {"color": " Sky ",
                            "icon": "ＳＴＡＲ"}}),
            {"deck": {"color": "sky", "icon": "star"}})
        # Lookup uses the cleaned key spelling.
        got = f.deck_cover_for(
            {"deck": {"color": "sky", "icon": "star"}},
            " deck ")
        self.assertTrue(got["custom"])
        self.assertEqual(got["color"], "sky")
        # Labels speak for look-alike spellings too.
        self.assertEqual(
            f.deck_cover_label("color", " SKY ", "en"),
            "Sky blue")
        # Repeats of one key update it; a repeat landing
        # after the cap still applies.
        raw = {f"d{i}": {"color": "sky", "icon": "star"}
               for i in range(f.DECK_COVER_MAX)}
        raw[" d0 "] = {"color": "rose", "icon": "moon"}
        cleaned = f.clean_deck_covers(raw)
        self.assertEqual(len(cleaned), f.DECK_COVER_MAX)
        self.assertEqual(cleaned["d0"],
                         {"color": "rose", "icon": "moon"})

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const full = {};"
            "for (let i = 0; i < 200; i++)"
            "  full['d' + i] = {color:'sky', icon:'star'};"
            "const newest = m.setDeckCover("
            "  full, 'new', 'rose', 'moon');"
            "const repeats = {};"
            "for (let i = 0; i < 200; i++)"
            "  repeats[' '.repeat(i + 1) + 'deck'] ="
            "    {color:'sky', icon:'star'};"
            "repeats.other = {color:'rose', icon:'moon'};"
            "const emojiKey = Object.keys(m.cleanDeckCovers({"
            "  ['\\u{1F4DA}'.repeat(300)]:"
            "    {color:'sky', icon:'star'}}))[0];"
            "const out = ["
            "  m.DECK_COVER_COLORS.map(([name, hex]) =>"
            "    Math.round(m.contrastRatio("
            "      m.deckCoverGlyphColor(name), hex) * 100)"
            "      / 100),"
            "  Object.keys(newest).length, newest.new,"
            "  newest.d0 === undefined,"
            "  m.cleanDeckCovers(newest).new,"
            "  m.cleanDeckCovers({' deck ':{color:' Sky ',"
            "    icon:'\\uFF33\\uFF34\\uFF21\\uFF32'}}),"
            "  m.deckCoverFor({deck:{color:'sky',"
            "    icon:'star'}}, ' deck ').custom,"
            "  m.cleanDeckCovers(repeats),"
            "  [...emojiKey].length];"
            "console.log(JSON.stringify(out));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertTrue(all(c >= 4.4 for c in got[0]), got[0])
        self.assertEqual(got[1:], [
            200, {"color": "rose", "icon": "moon"}, True,
            {"color": "rose", "icon": "moon"},
            {"deck": {"color": "sky", "icon": "star"}},
            True,
            {"deck": {"color": "sky", "icon": "star"},
             "other": {"color": "rose", "icon": "moon"}},
            300])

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
