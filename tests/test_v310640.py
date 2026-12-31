"""v3.10.640: scrolling unlocked (real-device report:
even swiping would not move). The clipping repair put
overflow-x:clip on the scrolling More card and the
sticky header owned touch-action:none; stale body lock
/ stuck morph class could pin screens the same way.
"""
import pathlib
import re
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
TAIL = CSS[CSS.index("v3.10.640"):]
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class ScrollUnlockTest(unittest.TestCase):
    def test_sheet_card_plain_vertical_scroller(self):
        self.assertIn(
            ".sheet-card{overflow-y:auto;overflow-x:hidden",
            TAIL)
        self.assertIn(
            ".more-card{overflow-x:hidden;overflow-y:auto",
            TAIL)
        self.assertNotIn("overflow-x:clip", TAIL)
        self.assertIn("touch-action:pan-y", TAIL)
        self.assertIn("-webkit-overflow-scrolling:touch",
                      TAIL)

    def test_header_scrolls_grabber_keeps_drag(self):
        self.assertIn(
            ".deck-sheet-head,.sheet-card>h2"
            "{touch-action:pan-y}", TAIL)
        # grabber drag-dismiss rule untouched earlier
        self.assertIn(".sheet-grabber{position:relative;"
                      "flex:none;touch-action:none", CSS)

    def test_menu_still_fits_safe_width(self):
        self.assertIn(".more-card{width:min(560px,100%)",
                      CSS)
        self.assertIn("minmax(0,1fr)", CSS)

    def test_stale_lock_cannot_pin(self):
        self.assertIn(
            'el.getAttribute("aria-hidden") !== "true"', JS)
        self.assertIn(".sheet-card.sheet-morphing", JS)
        self.assertIn(
            'body:not(.sheet-open):not(.stats-open)'
            '{overflow-y:auto}', TAIL)

    def test_version_consistent(self):
        self.assertTrue(re.fullmatch(r"3\.10\.\d+",
                                     f.__version__))
        for rel in ["package.json", "pyproject.toml",
                    "mobile/sw.js", "mobile/app.js",
                    "installer/cardmark.iss"]:
            self.assertIn(f.__version__,
                          ROOT.joinpath(rel).read_text(
                              encoding="utf-8"), rel)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
