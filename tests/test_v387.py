"""v3.8.7 scroll repair regression.

Real-device report: main screen would not scroll at all
(taps still worked). overflow-x:hidden on html+body makes
body a scroll container and Android WebView drops touch
scrolling; a stale sheet/stats lock could also stick.
"""
import unittest
import flashdrill as _fd
_V = _fd.__version__
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ScrollRepairTests(unittest.TestCase):
    def test_overflow_x_clip_wins(self):
        css = read("mobile/style.css")
        self.assertIn("html,body{overflow-x:clip}", css)
        # clip layer must come after the old hidden rule
        self.assertGreater(css.rindex("overflow-x:clip"),
                           css.index("overflow-x:hidden"))

    def test_body_pan_y(self):
        self.assertIn("body{touch-action:pan-y}",
                      read("mobile/style.css"))

    def test_unlocked_body_scrolls(self):
        self.assertIn(
            "body:not(.sheet-open):not(.stats-open)"
            "{overflow-y:visible}",
            read("mobile/style.css"))

    def test_heal_scroll_lock_wired(self):
        js = read("mobile/app.js")
        self.assertIn("function healScrollLock()", js)
        for hook in ('"pointerdown", healScrollLock',
                     '"touchstart", healScrollLock',
                     '"pageshow", healScrollLock',
                     '"visibilitychange"'):
            self.assertIn(hook, js)

    def test_sync_clears_stats_open(self):
        self.assertIn('classList.remove("stats-open")',
                      read("mobile/app.js"))

    def test_version_387(self):
        self.assertIn(f'__version__ = "{_V}"',
                      read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn("## [3.8.7]", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
