"""v3.10.421: typography — big numbers, long words, RTL, CJK."""
import pathlib
import re
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class Typography(unittest.TestCase):
    def test_big_numbers_step_down_on_narrow_screens(self):
        # rollNumber stamps the tier; CSS shrinks per tier.
        self.assertIn("function numberTier(value)", JS)
        self.assertIn("el.dataset.digits = String(numberTier(value))",
                      JS)
        self.assertIn("cardTextTier, numberTier, isLeech", JS)
        tail = CSS[CSS.index("v3.10.421 typography"):]
        # Stats cell overflows first (5 digits), dashboard at 6.
        self.assertIn(
            '.stats-metrics strong[data-digits="5"]{font-size:24px}',
            tail)
        self.assertIn(
            '.dashboard strong[data-digits="6"]{font-size:24px}',
            tail)
        for tier in ("7", "8", "9"):
            self.assertIn(f'[data-digits="{tier}"]', tail)
        # Only narrow screens shrink; display size otherwise.
        self.assertIn("@media (max-width:430px)", tail)

    def test_long_word_surfaces_wrap_anywhere(self):
        tail = CSS[CSS.index("v3.10.421 typography"):]
        for cls in (".match-tile", ".test-review-item",
                    ".quizlet-preview-label",
                    ".quizlet-preview-item"):
            self.assertIn(cls, tail)
        self.assertIn("overflow-wrap:anywhere", tail)
        # CJK kinsoku everywhere, not just on the card.
        self.assertIn("body{line-break:strict}", tail)

    def test_rtl_card_text_gets_dir_auto(self):
        # Question / answer / hint rendered divs, plus the
        # two printable-export cells that already had it.
        self.assertEqual(JS.count('dir="auto">'), 5)
        # Choices, match tiles, card browser.
        self.assertIn('label.dir = "auto"', JS)
        self.assertIn('tileText.dir = "auto"', JS)
        self.assertIn('main.dir = "auto"', JS)

    def test_desktop_summary_value_steps_down(self):
        block = APP[APP.index("v3.10.421: a long count"):]
        block = block[:600]
        self.assertIn("if len(value) > 8:", block)
        self.assertIn("size = min(size, 16)", block)
        self.assertIn("elif len(value) > 6:", block)
        self.assertIn("size = min(size, 19)", block)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
