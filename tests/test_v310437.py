"""v3.10.437: accessibility checked (touch, labels, contrast).

Opacity-dimmed live text sank below AA: the grade interval
preview (11px at .75) measured 3.05-3.37:1 on light panels
and accent-surface sublabels (.72-.8) fell to 3.78-4.33:1 in
the soft light themes.  They render at full opacity now.
Cover colour/icon buttons spoke their English code ids
("ink", "book") even in the Chinese UI; they speak plain
names in the UI language, phone and desktop.  The toast
Undo action meets the 44px touch floor both ways.
"""
import pathlib
import re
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


class V310437Accessibility(unittest.TestCase):
    def test_dimmed_live_text_full_opacity(self):
        css = read("mobile", "style.css")
        layer = css[css.index("v3.10.437 accessibility"):]
        for sel in (".grade-when", ".modes-open-current",
                    ".starred-banner.on "
                    ".starred-banner-text small",
                    ".folder-deck-row.on .deck-item-meta",
                    ".mode-tile.on .mode-tile-sub"):
            self.assertIn(sel, layer)
        self.assertIn("{opacity:1}", layer)
        # Full opacity clears AA where .72-.8 did not:
        # grade semantics on the light panel, and white
        # sublabels on the worst soft accent (lavender).
        for ink in ("#a15651", "#8a6535", "#4b755b",
                    "#5d6d81"):
            self.assertGreaterEqual(
                _contrast(ink, "#f7f7f8"), 4.5, ink)
        self.assertGreaterEqual(
            _contrast("#ffffff", "#6b628e"), 4.5)
        # Disabled controls keep their dim (inactive
        # components are exempt and must look inactive).
        self.assertIn(".grade:disabled{opacity:.45}", css)

    def test_cover_labels_speak_ui_language(self):
        self.assertEqual(
            f.deck_cover_label("color", "ink", "zh"), "墨黑")
        self.assertEqual(
            f.deck_cover_label("color", "ink", "en"),
            "Ink black")
        self.assertEqual(
            f.deck_cover_label("icon", "book", "zh"), "書本")
        self.assertEqual(
            f.deck_cover_label("icon", "bulb", "en"),
            "Light bulb")
        # Every stored id has a label in both languages,
        # and junk heals to the name, never blank.
        for name, _hex in f.DECK_COVER_COLORS:
            for lang in ("zh", "en"):
                self.assertTrue(
                    f.deck_cover_label("color", name, lang))
        for name in f.DECK_COVER_ICONS:
            for lang in ("zh", "en"):
                self.assertTrue(
                    f.deck_cover_label("icon", name, lang))
        self.assertEqual(
            f.deck_cover_label("color", "junk", "zh"), "junk")
        self.assertEqual(
            f.deck_cover_label("icon", None, "zh"), "")
        # Desktop tooltip/accessible name use the label,
        # not the raw id.
        app = read("flashdrill_app.py")
        self.assertIn(
            "deck_cover_label('color', name, self.language)",
            app)
        self.assertIn(
            "deck_cover_label('icon', name, self.language)",
            app)
        self.assertNotIn(
            "accessible_name=f\"{self._t('cover_color')}: "
            "{name}\"", app)

    def test_mobile_cover_labels_and_touch_floor(self):
        js = read("mobile", "app.js")
        self.assertIn("function deckCoverLabel(", js)
        self.assertIn(
            'deckCoverLabel("color", name, state.lang)', js)
        self.assertIn(
            'deckCoverLabel("icon", name, state.lang)', js)
        self.assertNotIn(
            'btn.setAttribute("aria-label", name);', js)
        css = read("mobile", "style.css")
        layer = css[css.index("v3.10.437 accessibility"):]
        self.assertIn(".toast-action{min-width:44px}", layer)
        # Floors that already held stay stated in CSS.
        self.assertIn(".draw-color{width:44px;height:44px;",
                      css)
        self.assertIn(".exam-exit{min-height:44px}", css)
        self.assertIn(".mode-exit{flex:0 0 auto;min-height:44px",
                      css)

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
