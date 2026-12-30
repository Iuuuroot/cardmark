"""v3.10.397: accessibility checked (focus, labels, touch).

Photo draw-pen colours were 32px targets with English-only
labels and colour-only selected state; the cover/draw/crop
tool likewise.  Now 44px, bilingual labels, aria-pressed
synced; theme group label follows language; toast action
gets a 44px tap height.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310397(unittest.TestCase):
    def test_draw_colors_touch_and_labels(self):
        css = read("mobile", "style.css")
        self.assertIn(".draw-color{width:44px;height:44px", css)
        self.assertNotIn(".draw-color{width:32px", css)
        html = read("mobile", "index.html")
        for key in ("drawColorRed", "drawColorBlack",
                    "drawColorBlue"):
            self.assertIn(f'data-i18n-aria="{key}"', html)
        self.assertNotIn('aria-label="red"', html)
        js = read("mobile", "app.js")
        for zh, en in (("紅色筆", "Red pen"),
                       ("黑色筆", "Black pen"),
                       ("藍色筆", "Blue pen")):
            self.assertIn(zh, js)
            self.assertIn(en, js)
        self.assertIn(
            'x.setAttribute("aria-pressed", String(x === b))',
            js)

    def test_photo_tool_selected_state_exposed(self):
        html = read("mobile", "index.html")
        self.assertIn('data-photo-mode="occ" '
                      'aria-pressed="true"', html)
        self.assertIn('data-photo-mode="draw" '
                      'aria-pressed="false"', html)
        js = read("mobile", "app.js")
        self.assertIn(
            'b.setAttribute("aria-pressed", String(on))', js)

    def test_theme_group_and_toast_action(self):
        html = read("mobile", "index.html")
        self.assertIn('id="theme-grid" class="theme-grid" '
                      'role="group" data-i18n-aria="themePick"',
                      html)
        self.assertNotIn('aria-label="theme"', html)
        css = read("mobile", "style.css")
        self.assertIn(".toast-action{", css)
        self.assertIn("min-height:44px;padding:10px 6px", css)
        self.assertIn(
            ".browser-item input{margin-top:2px;width:22px",
            css)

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
