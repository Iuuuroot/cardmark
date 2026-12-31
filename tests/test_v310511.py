"""Theme page: one row opens the picker, names never overlap.

Real-device video: theme cards inline in More repainted with
overlapping names / ghost text / scrambled layout on switch.
"""
import json
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ThemePage(unittest.TestCase):
    def test_one_row_opens_own_sheet(self):
        more = HTML[HTML.index('id="more-sheet"'):
                    HTML.index('id="theme-sheet"')]
        self.assertIn('id="theme-open"', more)
        self.assertIn('id="theme-current"', more)
        self.assertNotIn('id="theme-grid"', more)
        self.assertIn('id="theme-sheet"', HTML)
        self.assertIn('id="theme-close"', HTML)
        self.assertIn("function openThemeSheet()", JS)
        self.assertIn("function closeThemeSheet()", JS)
        self.assertIn('["theme-sheet", closeThemeSheet]', JS)

    def test_pick_updates_in_place(self):
        self.assertIn("function syncThemeSelection()", JS)
        self.assertIn("grid.replaceChildren(frag)", JS)
        self.assertIn("grid.dataset.lang === state.lang", JS)
        self.assertNotIn(
            "refreshAfterLangTheme();\n        renderThemePicker();",
            JS)

    def test_no_overlap_css(self):
        self.assertIn(
            ".theme-grid{grid-template-columns:"
            "repeat(2,minmax(0,1fr))}", CSS)
        self.assertIn(".theme-swatch{min-width:0;width:100%",
                      CSS)
        self.assertIn("html.theme-switching #theme-sheet", CSS)
        self.assertIn(
            "mobile v3.10.511 theme page tests OK",
            (ROOT / "tests/test_mobile.mjs").read_text())

    def test_desktop_one_row_opens_picker(self):
        # v3.10.526: the More row reads 更多主題 / More
        # themes (the name asked for); the picker title
        # stays 主題 / Theme.
        self.assertIn('("theme_more", "theme", '
                      'self._open_theme_picker)', APP)
        self.assertIn('"theme_more": "更多主題"', APP)
        self.assertIn('"theme_more": "More themes"', APP)
        self.assertIn("def _open_theme_picker(self)", APP)
        self.assertIn("def _close_theme_picker(self)", APP)
        more = APP[APP.index("def _open_more(self)"):
                   APP.index("def _open_theme_picker(self)")]
        self.assertNotIn("theme_swatches()", more)

    def test_version_consistent(self):
        version = flashdrill.__version__
        pkg = json.loads((ROOT / "package.json").read_text())
        self.assertEqual(pkg["version"], version)
        self.assertIn(f'version = "{version}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{version}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(
            JS.count(f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github/workflows" / wf).read_text()
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)


if __name__ == "__main__":
    unittest.main()
