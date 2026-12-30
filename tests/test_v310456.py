"""v3.10.456: typography re-check — nothing overflows.

Feedback and confirm lines carry the user's own text (the
correct answer in MC/typed feedback, the deck/folder name
in a delete confirm) but only had the default wrap, so one
unbroken word or URL widened past the card/sheet instead of
wrapping inside it, unlike the card text itself.  Every
prose surface that can carry user text now wraps anywhere
on the phone; the desktop feedback title wraps to the
window.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class TypographyRecheck(unittest.TestCase):
    def test_feedback_carries_user_text(self):
        # The surfaces really do embed user text, so the
        # wrap guard is load-bearing, not decoration.
        self.assertIn('t("mcWrong", { a: mcCurrent.correct })', JS)
        self.assertIn('t("typedWrong", { a: event.expected })', JS)
        self.assertIn('t("deleteDeckConfirm"', JS)
        self.assertIn("{ name: deck.name", JS)

    def test_prose_surfaces_wrap_anywhere(self):
        block = CSS[CSS.index("v3.10.456 typography"):]
        for sel in (".mc-feedback", ".confirm-text",
                    ".typed-feedback", ".blocks-feedback",
                    ".backup-text", ".done-text", ".exam-bar",
                    ".offline-bar", ".sheet-card h2",
                    ".mode-tile-sub", ".match-done"):
            self.assertIn(sel, block)
        self.assertIn("overflow-wrap:anywhere", block)
        self.assertIn("min-width:0", block)

    def test_desktop_feedback_title_wraps(self):
        self.assertEqual(APP.count(
            'wraplength=max(240, self.winfo_width()'), 2)
        # v3.10.482: the 60-char cut carries an ellipsis.
        self.assertIn('shown = shown[:59] + "…"', APP)
        self.assertIn('self._t("mc_wrong", answer=shown)', APP)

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
