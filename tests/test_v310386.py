"""v3.10.386: four modes wired, plain wording, roomier menus."""
import pathlib
import re
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310386(unittest.TestCase):
    def test_four_modes_have_handlers_and_exits(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        for mode in ("learn-mode", "mc-mode", "exam-mode", "match-mode"):
            self.assertIn(f'id="{mode}"', html)
            self.assertIn(f'$("{mode}").addEventListener("click"', js)
        for exit_id in ("learn-exit", "mc-exit"):
            self.assertIn(f'id="{exit_id}"', html)
            self.assertIn(f'$("{exit_id}")', js)

    def test_no_hollow_buttons(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        ids = re.findall(r'<button[^>]*\bid="([^"]+)"', html)
        self.assertGreater(len(ids), 100)
        missing = [i for i in ids if f'"{i}"' not in js]
        self.assertEqual(missing, [])

    def test_plain_wording_no_jargon(self):
        for src in (read("mobile", "app.js"), read("mobile", "index.html"),
                    read("flashdrill_app.py")):
            for jargon in ("困難卡", "今日到期", "目標保留率", "優化 FSRS"):
                self.assertNotIn(jargon, src)
        self.assertIn("今天要複習", read("mobile", "app.js"))
        self.assertIn("常答錯", read("mobile", "app.js"))

    def test_roomier_theme_and_photo(self):
        css = read("mobile", "style.css")
        self.assertIn("v3.10.386 theme menu", css)
        self.assertIn(".theme-grid{gap:var(--space-4)", css)
        self.assertIn(".photo-tools{gap:var(--space-3)", css)

    def test_version_stamps(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
