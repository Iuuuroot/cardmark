"""v3.10.416: landscape / tablet / small-screen layout."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = (ROOT / "mobile/style.css").read_text()
JS = (ROOT / "mobile/app.js").read_text()


class LayoutAudit(unittest.TestCase):
    def test_grade_when_wraps_inside_pill(self):
        # "in about 2 months" (~85px at 11px) vs a ~60-82px
        # pill on phones: the when-line must wrap, not spill.
        tail = CSS[CSS.index("v3.10.416"):]
        self.assertIn(".grade{white-space:normal}", tail)
        self.assertIn(".grade-when{white-space:normal", tail)
        self.assertIn("overflow-wrap:anywhere", tail)

    def test_photo_stage_height_capped_aspect_kept(self):
        tail = CSS[CSS.index("v3.10.416"):]
        # Stage shrink-wraps the image so normalised cover /
        # draw coordinates (percentages of the stage) stay
        # exact while the image height is capped.
        self.assertIn("#photo-stage{width:fit-content", tail)
        self.assertIn("max-height:min(56dvh,540px)", tail)
        self.assertIn("#photo-wrap #photo-preview{width:auto",
                      tail)

    def test_forecast_today_label_and_theme_foldable(self):
        tail = CSS[CSS.index("v3.10.416"):]
        self.assertIn(".stats-forecast{gap:3px}", tail)
        self.assertIn(
            ".stats-forecast .week-col:not(.today) .week-day",
            tail)
        self.assertIn(
            "@media (max-width:300px){\n"
            "  .theme-grid{grid-template-columns:1fr}", tail)
        # Tablet portrait cap and short-landscape widening
        # stay as deliberately audited before.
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
