"""v3.10.638: More menu fits inside the screen edges.

The centred More sheet kept an automatic minimum width
equal to its longest unbreakable line, so on a narrow
phone it grew wider than the viewport and both sides
(row text and chevrons) were clipped.  Landscape
two-column groups (1fr = minmax(auto,1fr)) and the
desktop fixed 460px label wrap had the same blowout.
"""
import pathlib
import re
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
TAIL = CSS[CSS.index("v3.10.638"):]
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class MoreMenuFitTest(unittest.TestCase):
    def test_card_can_shrink_to_safe_width(self):
        self.assertIn(".more-card{width:min(560px,100%)", TAIL)
        self.assertIn("max-width:100%;min-width:0", TAIL)
        self.assertIn("overflow-x:clip", TAIL)
        self.assertIn("env(safe-area-inset-left)", TAIL)
        self.assertIn("env(safe-area-inset-right)", TAIL)

    def test_every_level_shrinks_and_wraps(self):
        self.assertIn(
            ".more-card>*,.more-group,.more-row{"
            "min-width:0;max-width:100%}", TAIL)
        self.assertIn(".more-row{overflow-wrap:anywhere}", TAIL)
        self.assertIn(".more-row>*{min-width:0}", TAIL)
        self.assertIn("#gemini-key{min-width:0;max-width:100%}",
                      TAIL)

    def test_landscape_columns_cannot_blow_out(self):
        self.assertIn(
            "grid-template-columns:repeat(2,minmax(0,1fr))",
            TAIL)
        # the fix is the last word on the menu width
        self.assertGreater(
            CSS.rindex("minmax(0,1fr)"),
            CSS.rindex("grid-template-columns:1fr 1fr"))

    def test_desktop_label_wraps_inside_sheet(self):
        self.assertIn("wraplength=max(120, width - 8)", APP)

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
