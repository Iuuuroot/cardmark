"""Headless contract tests for the v2.7.x editorial typography.

The bundled OFL fonts must exist with their licences, stay small
enough to embed in the one-file exe, register without ever crashing
(fallback to system stacks), and the type scale / letterspacing /
CJK routing helpers must keep their editorial relationships.
"""

import tempfile
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"


class TestBundledFonts(unittest.TestCase):
    def test_font_files_exist_and_are_real_ttfs(self):
        total = 0
        for name in app.FONT_FILES:
            path = FONTS / name
            self.assertTrue(path.is_file(), name)
            data = path.read_bytes()
            self.assertGreater(len(data), 50_000, name)
            # TrueType sfnt magic.
            self.assertEqual(data[:4], b"\x00\x01\x00\x00", name)
            total += len(data)
        # Embedding budget: Latin faces ~1.2 MB plus the full-coverage
        # huninn CJK face (~4.9 MB) — still small inside a ~19 MB exe.
        self.assertLess(total, 7_000_000)

    def test_licences_ship_with_fonts(self):
        for name in app.FONT_LICENSE_FILES:
            path = FONTS / name
            self.assertTrue(path.is_file(), name)
            text = path.read_text(encoding="utf-8")
            self.assertIn("SIL OPEN FONT LICENSE", text, name)
        playfair = (FONTS / "OFL-PlayfairDisplay.txt").read_text(
            encoding="utf-8")
        self.assertIn("Playfair Display", playfair)
        inter = (FONTS / "OFL-Inter.txt").read_text(encoding="utf-8")
        self.assertIn("Inter", inter)
        huninn = (FONTS / "OFL-openhuninn.txt").read_text(
            encoding="utf-8")
        self.assertIn("jf open huninn", huninn)
        self.assertIn("justfont", huninn)

    def test_bundled_paths_resolve(self):
        paths = app.bundled_font_paths(FONTS)
        self.assertEqual([p.name for p in paths], list(app.FONT_FILES))
        self.assertEqual(app.bundled_font_paths(FONTS / "missing"), [])

    def test_registration_fallback_never_crashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp)
            self.assertEqual(
                app.register_bundled_fonts(font_dir=empty), [])
            self.assertEqual(
                app.register_bundled_fonts(platform="win32",
                                           font_dir=empty), [])
        # Wrong-platform / bogus library paths degrade to a list,
        # never an exception (on the matching platform it may succeed).
        result = app.register_bundled_fonts(platform="plan9")
        self.assertIsInstance(result, list)

    def test_packaging_embeds_fonts(self):
        workflow = (ROOT / ".github" / "workflows"
                    / "build-exe.yml").read_text(encoding="utf-8")
        bat = (ROOT / "BUILD_WINDOWS_EXE.bat").read_text(encoding="utf-8")
        self.assertIn('--add-data "fonts;fonts"', workflow)
        self.assertIn('--add-data "fonts;fonts"', bat)


class TestTypeScale(unittest.TestCase):
    def test_editorial_ladder(self):
        scale = app.TYPE_SCALE
        self.assertGreater(scale["wordmark"], scale["card_question"])
        self.assertGreater(scale["card_question"], scale["card_answer"])
        self.assertGreater(scale["card_answer"], scale["body"])
        self.assertGreaterEqual(scale["body"], scale["button"])
        self.assertGreater(scale["button"], scale["label"])
        self.assertGreaterEqual(scale["micro"], scale["label"])
        self.assertGreaterEqual(scale["wordmark"], 34)
        self.assertGreaterEqual(scale["card_question"], 26)

    def test_stacks_are_bundled_first_system_last(self):
        self.assertEqual(app.FONT_DISPLAY_STACK[0],
                         "Playfair Display SemiBold")
        self.assertEqual(app.FONT_STACK[0], "Inter")
        self.assertEqual(app.FONT_MEDIUM_STACK[0], "Inter Medium")
        self.assertEqual(app.FONT_SEMIBOLD_STACK[0], "Inter SemiBold")
        self.assertIn("Microsoft JhengHei UI", app.FONT_CJK_STACK)
        for stack in (app.FONT_DISPLAY_STACK, app.FONT_STACK,
                      app.FONT_MEDIUM_STACK, app.FONT_SEMIBOLD_STACK,
                      app.FONT_CJK_STACK, app.FONT_NUM_STACK):
            self.assertGreaterEqual(len(stack), 3)


class TestAllCapsWordmark(unittest.TestCase):
    def test_wordmark_is_all_caps_display_name(self):
        self.assertEqual(app.WORDMARK, "CARDMARK")
        self.assertEqual(app.WORDMARK, app.WORDMARK.upper())
        # Technical name (paths / repo / commands) stays lowercase.
        self.assertEqual(app.APP_NAME, "cardmark")
        self.assertEqual(app.DISPLAY_NAME, "CardMark")
        self.assertEqual(app.WORDMARK.lower(), app.APP_NAME)

    def test_window_titles_use_all_caps_wordmark(self):
        for lang in ("zh", "en"):
            self.assertTrue(
                app.STRINGS[lang]["title"].startswith("CARDMARK"),
                lang)

    def test_wordmark_tracking_and_size(self):
        spaced = app.letterspace(app.WORDMARK)
        self.assertEqual(spaced.replace("\u2009", ""), "CARDMARK")
        self.assertIn("\u2009", spaced)
        # All-caps runs wider: stepped down from 38, still the
        # largest rung of the ladder.
        self.assertLessEqual(app.TYPE_SCALE["wordmark"], 36)
        self.assertGreater(app.TYPE_SCALE["wordmark"],
                           app.TYPE_SCALE["card_question"])

    def test_readme_headings_use_all_caps_wordmark(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("# 🃏 CardMark", readme)
        self.assertIn("### CardMark —", readme)
        # Technical names in the README stay lowercase.
        self.assertIn("github.com/Iuuuroot/cardmark", readme)
        self.assertIn("`cardmark.exe`", readme)


class TestLetterspacingAndCjkRouting(unittest.TestCase):
    def test_latin_micro_label_is_tracked_uppercase(self):
        spaced = app.letterspace("Question")
        self.assertTrue(spaced.startswith("Q"))
        self.assertIn("\u2009", spaced)
        self.assertEqual(spaced.replace("\u2009", ""), "QUESTION")
        self.assertEqual(
            app.letterspace("Flashcards · SM-2").replace("\u2009", ""),
            "FLASHCARDS·SM-2")

    def test_cjk_label_is_tracked_without_case_change(self):
        spaced = app.letterspace("題目")
        self.assertEqual(spaced.replace("\u2009", ""), "題目")
        self.assertIn("\u2009", spaced)
        self.assertEqual(app.letterspace(""), "")

    def test_cjk_detection_and_family_routing(self):
        self.assertTrue(app.contains_cjk("顯示答案"))
        self.assertTrue(app.contains_cjk("第 1 / 20 張"))
        self.assertFalse(app.contains_cjk("Show answer 404"))
        self.assertEqual(
            app.text_font_family("開啟", "Inter Medium", "JhengHei"),
            "JhengHei")
        self.assertEqual(
            app.text_font_family("Open", "Inter Medium", "JhengHei"),
            "Inter Medium")


if __name__ == "__main__":
    unittest.main()
