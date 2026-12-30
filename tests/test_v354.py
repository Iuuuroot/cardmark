"""v3.5.4 mobile typography/spacing assertions."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "mobile" / "style.css").read_text(encoding="utf-8")
BLOCK = CSS.split("v3.5.4: typography", 1)[1]


class TypographyTests(unittest.TestCase):
    def test_question_serif_lighter_and_airier(self):
        self.assertIn("font-size:clamp(23px,6vw,26px)", BLOCK)
        self.assertIn("line-height:1.52", BLOCK)
        self.assertIn("font-weight:400", BLOCK)

    def test_no_fake_bold_ui_text(self):
        self.assertIn(".pill,.mode,.grade,.mc-option{font-weight:500", BLOCK)

    def test_roomier_card_and_rows(self):
        self.assertIn("#card{padding:34px 30px", BLOCK)
        self.assertIn(".hint-next{gap:12px", BLOCK)
        self.assertIn("#grades{margin-top:14px;gap:10px}", BLOCK)

    def test_reveal_pill_letter_spacing_tightened(self):
        self.assertIn("letter-spacing:.12em", BLOCK)

    def test_mc_options_stack_full_width(self):
        block = CSS.split("v3.5.4 MC options", 1)[1]
        self.assertIn("#mc-options{grid-template-columns:1fr", block)
        self.assertIn(".mc-option{width:100%", block)
        self.assertIn("text-align:left", block)
        self.assertIn("font-size:15px", block)
        self.assertIn("line-height:1.6", block)
        self.assertIn("border-radius:22px", block)
        self.assertIn(".mc-badge{", block)
        self.assertIn("border-radius:50%", block)

    def test_mc_badge_markup_and_desktop_stack(self):
        root = ROOT
        js = (root / "mobile" / "app.js").read_text(encoding="utf-8")
        self.assertIn('badge.className = "mc-badge"', js)
        self.assertIn('label.className = "mc-label"', js)
        app = (root / "flashdrill_app.py").read_text(encoding="utf-8")
        self.assertIn("full-width stacked cards", app)
        self.assertNotIn("text[:43]", app)

    def test_version(self):
        import flashdrill
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
