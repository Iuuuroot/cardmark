"""v3.7.4 simpler toolbar regression tests."""
import pathlib
import flashdrill as _fd
_V = _fd.__version__
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


class MobileToolbarTests(unittest.TestCase):
    def setUp(self):
        self.html = read("mobile", "index.html")

    def test_footer_has_at_most_two_controls(self):
        footer = re.search(
            r'<footer class="tools">(.*?)</footer>', self.html, re.S).group(1)
        controls = re.findall(r"<(?:button|label)\b", footer)
        self.assertLessEqual(len(controls), 2)
        for token in ('id="more-open"', 'id="add"'):
            self.assertIn(token, footer)
        for token in ('id="image-open"', 'for="import-file"'):
            self.assertNotIn(token, footer)
            self.assertIn(token, self.html)  # lives in More sheet

    def test_minimal_card_actions(self):
        js = read("mobile", "app.js")
        # Grades take no space until the answer is shown.
        self.assertIn('setHidden($("grades"), !card || !revealed)', js)
        # Icon-only hint/speak/next row with aria labels.
        self.assertIn('class="hint-next icon-row"', self.html)
        for token in ('data-i18n-aria="hint"', 'data-i18n-aria="next"',
                      'data-i18n-aria="speakQ"',
                      'data-i18n-aria="speakA"'):
            self.assertIn(token, self.html)
        # Scope chips inside the mode sheet, not on main screen:
        # nav.modes appears after the mode-sheet opening tag.
        self.assertLess(self.html.index('id="mode-sheet"'),
                        self.html.index('class="modes"'))
        # Storage note tucked into More; reveal hint line gone.
        self.assertLess(self.html.index('id="more-sheet"'),
                        self.html.index('id="storage"'))
        self.assertNotIn('data-i18n="revealHint"', self.html)

    def test_more_sheet_keeps_every_feature_id(self):
        self.assertIn('id="more-sheet"', self.html)
        for token in ("browser", "edit-card", "delete-card",
                      "folders-open", "plan-open", "import-csv-file",
                      "quizlet-open", "export", "backup-export",
                      "backup-file", "share-open", "print-export",
                      "sample", "camera-file", "album-file"):
            self.assertIn('id="%s"' % token, self.html, token)

    def test_no_duplicate_ids(self):
        ids = re.findall(r'id="([^"]+)"', self.html)
        self.assertEqual(len(ids), len(set(ids)))

    def test_version_374(self):
        self.assertIn(f'const CACHE = "cardmark-v{_V}"',
                      read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))


class DesktopToolbarTests(unittest.TestCase):
    def test_more_sheet_wiring(self):
        src = read("flashdrill_app.py")
        self.assertIn("btn_more", src)
        self.assertIn("_open_more", src)
        self.assertNotIn("btn_decks", src)
        self.assertNotIn("btn_stats_page", src)
        # Minimal pass 2: import/image only in the More sheet,
        # grades hidden until reveal, icon-only card actions.
        self.assertIn("self.btn_open = self.btn_more", src)
        self.assertIn("self.btn_image = self.btn_more", src)
        self.assertIn('("import_deck", "import_deck", self._open_files)',
                      src)
        self.assertIn("grade_row.pack_forget()", src)
        self.assertIn("active and session.revealed", src)


if __name__ == "__main__":
    unittest.main()


class MoreMenuTests(unittest.TestCase):
    """More is a real menu: icon chip + label + chevron rows."""

    def test_every_more_row_has_icon(self):
        html = read("mobile", "index.html")
        rows = html.count('class="more-row')
        self.assertEqual(rows, html.count("data-icon="))
        self.assertGreaterEqual(rows, 15)

    def test_menu_css(self):
        css = read("mobile", "style.css")
        for token in (".more-row::before", "attr(data-icon)",
                      "menu-rise", ".more-row:active"):
            self.assertIn(token, css)

    def test_desktop_menu_rows(self):
        src = read("flashdrill_app.py")
        self.assertIn("chevron=True", src)
        self.assertIn('align="left"', src)


class FluidMotionTests(unittest.TestCase):
    def test_fluid_css(self):
        css = read("mobile", "style.css")
        for token in (".seg-indicator", "translate3d",
                      "cubic-bezier(.22,1,.36,1)",
                      "cubic-bezier(.34,1.32,.42,1)",
                      "scale(.965)", "prefers-reduced-motion",
                      "safe-area-inset-bottom"):
            self.assertIn(token, css)

    def test_seg_indicator_js(self):
        js = read("mobile", "app.js")
        self.assertIn("syncSegIndicator", js)
        self.assertIn("seg-indicator", js)


class MoreIconChipTests(unittest.TestCase):
    """Every More row: distinct colored chip + white vector glyph."""

    def test_mobile_icons_distinct_and_vector(self):
        html = read("mobile", "index.html")
        icons = re.findall(r'data-icon="([^"]+)"', html)
        self.assertGreaterEqual(len(icons), 15)
        self.assertEqual(len(icons), len(set(icons)), icons)
        css = read("mobile", "style.css")
        for name in icons:
            self.assertIn(f'.more-row[data-icon="{name}"]', css, name)
        self.assertIn("--chip:", css)
        self.assertIn("data:image/svg+xml", css)
        # No emoji glyphs left in the menu.
        self.assertNotRegex(html, r'data-icon="[^a-z"]')

    def test_desktop_chip_colors_distinct_rows(self):
        src = read("flashdrill_app.py")
        self.assertIn("MORE_CHIP_COLORS", src)
        self.assertIn("chip_color=MORE_CHIP_COLORS.get(icon_key)", src)
        for glyph in ("tray_import", "pencil", "trash", "calendar",
                      "table", "printer", "drive", "link", "list"):
            self.assertIn(f'"{glyph}"', src, glyph)
