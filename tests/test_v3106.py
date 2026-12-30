"""v3.10.6 regression: More-menu icon clipping + owed items.

Real-device screenshot: last row of each More group (and
single-row groups) had its coloured icon chip sliced flat
at the group edge.  Root cause: .sheet-card is a flex
column capped at 88dvh; flex items shrink by default, so
group cards compressed below content height and
.more-group overflow:hidden clipped the chip.  Groups/rows
are flex:none now — the card scrolls instead.

Also: closing opacity snapshot (no forced-1 jump), desktop
chip reserve/chevron scale with UI_SCALE, hit-test wording
corrected (not verified), closing-blocked tradeoff stated.
"""
import pathlib
import unittest

import flashdrill
_V = flashdrill.__version__

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class MoreIconClipping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = read("mobile", "style.css")
        cls.tail = cls.css.rsplit("v3.10.6 More-menu", 1)[1]

    def test_groups_and_rows_never_flex_shrink(self):
        self.assertIn(
            "#more-sheet .more-card>*,"
            "#image-sheet .more-card>*{flex:none}", self.tail)
        self.assertIn(".more-group{flex:none}", self.tail)
        self.assertIn(".more-row{flex:none;min-height:66px",
                      self.tail)

    def test_chip_fixed_size_centred(self):
        self.assertIn(
            ".more-row::before{flex:0 0 var(--icon-chip);"
            "align-self:center}", self.tail)

    def test_card_scrolls_instead_of_compressing(self):
        # the cap + scroll that made shrink possible stays;
        # flex:none above is what routes overflow to scroll
        self.assertIn("max-height:88dvh;overflow-y:auto",
                      self.css)


class ClosingOpacitySnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = read("mobile", "style.css")
        cls.js = read("mobile", "app.js")

    def test_hide_snapshots_opacity_before_show_drops(self):
        hide = self.js.split("function hideSheet(", 1)[1]
        hide = hide.split("function openModeSheet(", 1)[0]
        snap = hide.index("getComputedStyle(card).opacity")
        drop = hide.index('sheet.classList.remove("show")')
        self.assertLess(snap, drop)
        self.assertIn("card.style.opacity =", hide)

    def test_show_clears_snapshot(self):
        show = self.js.split("function showSheet(", 1)[1]
        show = show.split("function hideSheet(", 1)[0]
        self.assertIn('card.style.opacity = ""', show)

    def test_closing_card_no_forced_opacity_last_rule(self):
        tail = self.css.rsplit("v3.10.6 More-menu", 1)[1]
        block = tail.split(".closing .sheet-card", 1)[1]
        block = block.split("}", 1)[0]
        self.assertNotIn("opacity:1", block)
        self.assertIn("transition:transform", block)

    def test_closing_blocked_tradeoff_stated(self):
        self.assertIn("Closing-blocked tradeoff", self.js)
        self.assertIn("ALL taps are blocked", self.js)
        self.assertIn("Closing-blocked tradeoff",
                      read("CHANGELOG.md"))


class ChipScaleAndWording(unittest.TestCase):
    def test_desktop_chip_reserve_and_chevron_scaled(self):
        src = read("flashdrill_app.py")
        self.assertIn("- 30 * UI_SCALE)", src)
        self.assertIn("w - ix - 18 * UI_SCALE", src)
        self.assertIn("18 * UI_SCALE)", src)
        self.assertNotIn("w - tx - ix - 30)", src)
        self.assertNotIn("w - ix - 18, h / 2", src)

    def test_hit_test_not_claimed_verified(self):
        changelog = read("CHANGELOG.md")
        self.assertNotIn("verified with elementFromPoint",
                         changelog)
        self.assertIn("hit-test harness prepared", changelog)
        for name in ("build-apk.yml", "build-exe.yml"):
            wf = read(".github", "workflows", name)
            self.assertNotIn("hit-test verified", wf, name)
            self.assertNotIn("hit-test 驗證", wf, name)
            first = wf.split("- **v", 1)[1]
            self.assertTrue(first.startswith(_V), name)
            self.assertIn("牌組封面＋今日推薦", wf, name)

    def test_version_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"',
                      read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"',
                      read("package.json"))
        self.assertIn(f"cardmark-v{_V}",
                      read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        self.assertIn("## [3.10.12]", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
