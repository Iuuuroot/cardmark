"""v3.10.447: landscape / tablet, not clipped or cramped.

Wide screens kept portrait one-column layouts: four
58px multiple-choice options (~268px) in a 390px-tall
landscape viewport, the 24-theme menu in 12 rows inside
the widened 760px sheet, the deck list in one column,
and the study card at its 284px portrait minimum.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = (ROOT / "mobile/style.css").read_text()
JS = (ROOT / "mobile/app.js").read_text()
TAIL = CSS[CSS.index("v3.10.447"):]


class LandscapeTablet(unittest.TestCase):
    def test_mc_options_two_columns_wide(self):
        # Short landscape and tablet both halve the
        # options block; minmax(0,1fr) keeps long
        # options wrapping instead of widening.
        self.assertEqual(
            TAIL.count(
                "#mc-options{grid-template-columns:"
                "repeat(2,minmax(0,1fr))}"), 2)
        self.assertIn(
            "@media (orientation:landscape) and "
            "(max-height:500px)", TAIL)
        self.assertIn(
            "@media (min-width:700px) and "
            "(min-height:600px)", TAIL)
        # Portrait phone stays one column.
        self.assertIn(
            "#mc-options{grid-template-columns:1fr", CSS)

    def test_theme_and_deck_use_sheet_width(self):
        # 760px sheet: three theme columns (~226px
        # each, wider than the phone two-column card)
        # and two deck columns (~350px each).
        self.assertIn(
            ".theme-grid{grid-template-columns:"
            "repeat(3,minmax(0,1fr))}", TAIL)
        self.assertIn(
            "#deck-list{display:grid;", TAIL)
        self.assertIn(
            "grid-template-columns:repeat(2,minmax(0,1fr));",
            TAIL)
        # Foldable one-column theme menu unchanged.
        self.assertIn(
            "@media (max-width:300px){\n"
            "  .theme-grid{grid-template-columns:1fr}", CSS)

    def test_study_card_short_landscape(self):
        self.assertIn(
            "#card{min-height:200px;padding:24px 28px}",
            TAIL)
        # Portrait minimum and tablet body cap stay.
        self.assertIn("#card{padding:34px 30px;"
                      "min-height:284px}", CSS)
        self.assertIn("body{margin:0 auto;max-width:560px;",
                      CSS)
        self.assertIn(".sheet-card{width:min(760px,100%)}",
                      CSS)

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
