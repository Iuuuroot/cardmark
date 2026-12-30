"""v3.9.3 sheet closing hit-test true-fix regression.

An inert subtree is not hit-testable, so inerting the sheet
container made taps fall through the fading shell despite
pointer-events:auto.  Only .sheet-card goes inert now; the
container stays live and catches taps until it hides.
"""
import pathlib
import unittest

import flashdrill
_V = flashdrill.__version__

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V393Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")
        cls.css = read("mobile", "style.css")
        cls.hide = cls.js.split("function hideSheet(id)", 1)[1]
        cls.hide = cls.hide.split("function openModeSheet", 1)[0]
        cls.show = cls.js.split("function showSheet(id", 1)[1]
        cls.show = cls.show.split("function hideSheet(id)", 1)[0]

    def test_hide_inerts_card_never_container(self):
        self.assertIn("card.inert = true", self.hide)
        self.assertIn('sheet.querySelectorAll(".sheet-card")',
                      self.hide)
        self.assertIn("sheet.inert = false", self.hide)
        self.assertNotIn("sheet.inert = true", self.js)
        # card goes inert synchronously, before the hide timer
        self.assertLess(self.hide.index("card.inert = true"),
                        self.hide.index("setTimeout"))
        self.assertIn('classList.add("closing")', self.hide)

    def test_show_clears_inert_both(self):
        self.assertIn("sheet.inert = false", self.show)
        self.assertIn("card.inert = false", self.show)
        self.assertIn('classList.remove("closing")', self.show)

    def test_container_catches_taps_children_dead(self):
        self.assertIn(
            '[id$="-sheet"].closing,#sheet.closing'
            '{pointer-events:auto}', self.css)
        self.assertIn(".closing *{pointer-events:none!important}",
                      self.css)

    def test_closest_inert_guards_follow_card(self):
        # focusableIn: children of the inert card are excluded
        self.assertIn('!el.closest(".closing") && '
                      '!el.closest("[inert]")', self.js)
        # autofocus / focus-return / Tab fallback all check inert
        self.assertIn('!auto.closest("[inert]")', self.js)
        self.assertIn('!back.closest("[inert]")', self.js)
        self.assertIn('ae.closest("[inert]")', self.js)
        # drag guard reads the card, not the container
        self.assertIn('sheet.classList.contains("closing") || '
                      'card.inert', self.js)
        self.assertNotIn("sheet.inert)", self.js)

    def test_rules_kept(self):
        self.assertIn("html,body{overflow-x:clip}", self.css)
        self.assertIn("--icon-chip:36px", self.css)
        self.assertIn("--bg:#ffffff", self.css)
        self.assertIn("jf open huninn", self.css)
        self.assertIn("MIT", read("LICENSE"))

    def test_version_and_changelog(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', self.js)
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        head = read("CHANGELOG.md").split("## [3.9.2]")[0]
        self.assertIn("## [3.9.3]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)


if __name__ == "__main__":
    unittest.main()
