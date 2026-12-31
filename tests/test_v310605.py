"""v3.10.605: accessibility re-checked, a finished
session hands focus to Again and names say what you see.

Finishing MC/exam/Learn/typed hid or disabled the focused
option/input and focus fell to <body>; the theme button's
spoken name never said the theme written on it and the
language button used the wrong voice; a landed Blocks
word never said the lives left; the browser checkbox read
glyphs, bracketed meta and an English "new"; and the
search boxes never named the list they control.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310605Accessibility(unittest.TestCase):
    def test_finish_focus_handed_to_again(self):
        src = read("mobile", "app.js")
        self.assertIn("function focusDoneIfDropped()", src)
        # Only a dropped focus is rescued: a timer finish
        # must not steal focus from an open sheet.
        self.assertIn(
            "document.activeElement === document.body", src)
        # grade (MC/normal), Learn, typed and exam finishes.
        self.assertGreaterEqual(
            src.count("focusDoneIfDropped();"), 4)

    def test_theme_and_language_names(self):
        src = read("mobile", "app.js")
        # Visible theme name rides in the accessible name,
        # in render and in the theme-only refresh.
        self.assertEqual(
            src.count('t("ariaTheme") + "\\uFF1A" +'), 2)
        self.assertIn('setAttr($("lang"), "lang",', src)
        self.assertIn('state.lang === "zh" ? "en" : "zh-Hant"',
                      src)

    def test_blocks_lives_in_words(self):
        self.assertEqual(
            app.translate("zh", "blocks_lives_left", n=2),
            "還剩 2 條命")
        self.assertEqual(
            app.translate("en", "blocks_lives_left", n=2),
            "2 lives left")
        self.assertEqual(
            app.translate("en", "blocks_lives_left", n=1),
            "1 life left")
        self.assertIn(
            'self._t("blocks_lives_left"',
            read("flashdrill_app.py"))
        src = read("mobile", "app.js")
        self.assertIn('t("blocksLivesLeft"', src)
        self.assertIn('["lives left", "life left"]', src)
        self.assertIn(("lives left", "life left"),
                      app._COUNT_COPY_SINGULARS)

    def test_browser_rows_plain_words(self):
        self.assertEqual(
            app.translate("zh", "browser_new"), "還沒學過")
        self.assertEqual(
            app.translate("en", "browser_due",
                          date="2027-01-01"),
            "Due 2027-01-01")
        desktop = read("flashdrill_app.py")
        self.assertNotIn("due {rec.get('due') or 'new'}",
                         desktop)
        src = read("mobile", "app.js")
        self.assertNotIn('rec.due || "new"', src)
        self.assertIn('box.setAttribute("aria-label", [', src)
        self.assertIn('t("browserAccuracy"', src)

    def test_search_boxes_name_their_lists(self):
        html = read("mobile", "index.html")
        self.assertIn('id="search" type="search" '
                      'autocomplete="off" enterkeyhint="search" '
                      'aria-controls="results"', html)
        self.assertIn('aria-controls="browser-list"', html)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{f.__version__} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.600 —", notes)


if __name__ == "__main__":
    unittest.main()
