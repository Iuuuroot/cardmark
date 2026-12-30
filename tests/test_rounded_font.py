"""v3.4.0 rounded Chinese type: jf open huninn bundled everywhere.

The toolbar Chinese （開啟／拍照圖片／搜尋／新增卡） must render in the
rounded huninn face on desktop and mobile, with its OFL licence
shipping alongside, and migration results must use posix separators
on Windows too (the v3.2.0 EXE workflow failure).
"""

import tempfile
import flashdrill as _fd
_V = _fd.__version__
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


class TestHuninnDesktop(unittest.TestCase):
    def test_font_and_licence_ship(self):
        font = ROOT / "fonts" / "jf-openhuninn-2.1.ttf"
        self.assertTrue(font.is_file())
        data = font.read_bytes()
        self.assertEqual(data[:4], b"\x00\x01\x00\x00")  # TrueType
        self.assertGreater(len(data), 4_000_000)  # full CJK coverage
        licence = (ROOT / "fonts" / "OFL-openhuninn.txt").read_text(
            encoding="utf-8")
        self.assertIn("SIL OPEN FONT LICENSE", licence)
        self.assertIn("jf open huninn", licence)
        self.assertIn("jf-openhuninn-2.1.ttf", app.FONT_FILES)
        self.assertIn("OFL-openhuninn.txt", app.FONT_LICENSE_FILES)

    def test_cjk_stack_prefers_huninn(self):
        self.assertEqual(app.FONT_CJK_STACK[0], "jf-openhuninn-2.1")
        self.assertEqual(app.FONT_CJK_STACK[1], "jf open 粉圓 2.1")
        # System Traditional-Chinese fonts remain as fallback.
        self.assertIn("Microsoft JhengHei UI", app.FONT_CJK_STACK)
        self.assertEqual(
            app.choose_font_family(
                app.FONT_CJK_STACK, {"jf open 粉圓 2.1", "DejaVu Sans"}),
            "jf open 粉圓 2.1")
        self.assertEqual(
            app.choose_font_family(
                app.FONT_CJK_STACK, {"Microsoft JhengHei UI"}),
            "Microsoft JhengHei UI")

    def test_toolbar_chinese_routes_to_cjk_family(self):
        for label in ("開啟", "拍照/圖片", "搜尋", "新增卡", "顯示答案"):
            self.assertEqual(
                app.text_font_family(label, "Inter Medium",
                                     app.FONT_CJK_STACK[0]),
                "jf-openhuninn-2.1", label)
        self.assertEqual(
            app.text_font_family("Open", "Inter Medium",
                                 app.FONT_CJK_STACK[0]),
            "Inter Medium")


class TestHuninnMobile(unittest.TestCase):
    def test_woff2_and_licence_in_webdir(self):
        # Capacitor webDir is mobile/, so the font must live there.
        font = ROOT / "mobile" / "fonts" / "jf-openhuninn-2.1.woff2"
        self.assertTrue(font.is_file())
        self.assertEqual(font.read_bytes()[:4], b"wOF2")
        self.assertGreater(font.stat().st_size, 1_500_000)
        self.assertTrue(
            (ROOT / "mobile" / "fonts" / "OFL-openhuninn.txt").is_file())

    def test_css_font_face_and_family_order(self):
        css = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")
        self.assertIn("@font-face", css)
        self.assertIn('url("fonts/jf-openhuninn-2.1.woff2")', css)
        self.assertIn('font-family:"jf open huninn"', css)
        # Body: huninn first, system fallback kept.
        body = css.split("body{", 1)[1].split("}", 1)[0]
        self.assertLess(body.index('"jf open huninn"'),
                        body.index('"PingFang TC"'))
        # Card question: Latin serif first, huninn for Chinese glyphs.
        question = css.split(".q{", 1)[1].split("}", 1)[0]
        self.assertIn('"jf open huninn"', question)
        sw = (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8")
        self.assertIn("fonts/jf-openhuninn-2.1.woff2", sw)
        self.assertIn(f"cardmark-v{_V}", sw)


class TestMigrationPosixPaths(unittest.TestCase):
    def test_copied_names_use_forward_slashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"XDG_DATA_HOME": tmp}
            legacy = app.app_data_dir(
                env=env, platform="linux", home=Path(tmp),
                name=app.LEGACY_APP_NAME)
            (legacy / "decks").mkdir(parents=True)
            (legacy / "decks" / "a.md").write_text(
                "Q: a\nA: b\n", encoding="utf-8")
            copied = app.migrate_legacy_data(
                env=env, platform="linux", home=Path(tmp))
            self.assertEqual(copied, ["decks/a.md"])
            self.assertTrue(all("\\" not in name for name in copied))


if __name__ == "__main__":
    unittest.main()
