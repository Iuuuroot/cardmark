"""v3.10.74: sheet-child clipping fix (real-device report).

The mode sheet's scope-chip row (.modes) was compressed to
2px: .sheet-card is a height-capped flex column, flex items
shrink by default, and .modes' legacy overflow-y:hidden
zeroed its automatic minimum size. Headless measurement
before: modes clientHeight 2 vs scrollHeight 218; after:
218 == 218 at 390x844 / 360x740 / 412x915, every sheet
scanned, tall-content stress pass clean.
"""
import pathlib
import unittest

import flashdrill as f

CSS = (pathlib.Path(__file__).resolve().parent.parent
       / "mobile" / "style.css").read_text(encoding="utf-8")


class SheetClippingTests(unittest.TestCase):
    def test_no_sheet_child_shrinks(self):
        self.assertIn(".sheet-card>*{flex:none}", CSS)

    def test_modes_overflow_visible_in_mode_sheet(self):
        self.assertIn("#mode-sheet .modes{overflow:visible}", CSS)

    def test_fix_is_late_layer(self):
        # Must win over the legacy .modes overflow-y:hidden rule.
        self.assertGreater(
            CSS.rindex(".sheet-card>*{flex:none}"),
            CSS.index("overflow-y:hidden"))

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
