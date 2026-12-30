"""v3.5.2: mobile responsive layout fixes.

Real-device screenshots showed the CARDMARK masthead squeezed by
the Statistics pill, the page shifting sideways, and EN/ZH
buttons changing size (round vs tall oval). The CSS contract:
two-row header, clamp masthead, equal-width nowrap action pills,
global overflow-x hidden, consistent button min-height.
"""
import pathlib
import unittest

import flashdrill
_V = flashdrill.__version__

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")


class ResponsiveLayoutTests(unittest.TestCase):
    def test_version(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"cardmark-v{_V}",
                      (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8"))

    def test_no_horizontal_shift(self):
        self.assertIn("html,body{overflow-x:clip", CSS)
        self.assertIn("box-sizing:border-box", CSS)
        self.assertIn("min-width:0", CSS)

    def test_header_stats_right_of_masthead(self):
        html = (ROOT / "mobile" / "index.html").read_text(encoding="utf-8")
        self.assertIn('class="header-top"', html)
        self.assertLess(html.index("<h1>CARDMARK</h1>"),
                        html.index('id="stats-open"'))
        self.assertLess(html.index('id="stats-open"'),
                        html.index('class="header-actions"'))
        self.assertIn("font-size:clamp(22px,6.4vw,30px)", CSS)
        self.assertIn(".stats-pill{flex:0 0 auto", CSS)
        self.assertIn("grid-template-columns:repeat(2,minmax(0,1fr))", CSS)

    def test_buttons_nowrap_consistent_size(self):
        self.assertIn("white-space:nowrap;min-height:44px", CSS)
        self.assertIn(".header-actions .pill{width:100%", CSS)

    def test_modes_scroll_inside_page(self):
        self.assertIn(".modes{max-width:100%;overflow-x:auto", CSS)


if __name__ == "__main__":
    unittest.main()
