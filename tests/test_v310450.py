"""v3.10.450: every button does something or says why.

Editing an existing photo card showed the Gemini
auto-make button, but its handler silently returned
whenever a card was being edited — a hollow button.
It now explains in plain words that auto-make is for
a new photo.  A wiring guard also keeps every static
button in the phone page connected to a handler.
"""
import pathlib
import re
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()


class NoHollowButtons(unittest.TestCase):
    def test_editing_photo_card_gemini_explains(self):
        self.assertIn('toast(t("geminiEditCard"))', JS)
        self.assertNotIn(
            "if (!pendingPhoto || assessmentBlocked()"
            " || editingCard) return;", JS)
        # Plain words in both languages.
        self.assertIn("這張卡已經做好了", JS)
        self.assertIn("This card is already made", JS)
        # Crop with no photo explains instead of silence.
        self.assertIn(
            'if (!pendingPhoto) { toast(t("cropNone"));'
            ' return; }', JS)

    def test_every_static_button_is_wired(self):
        ids = re.findall(
            r'<button[^>]*\bid="([^"]+)"', HTML)
        self.assertGreater(len(ids), 100)
        for button_id in ids:
            self.assertIn(
                button_id, JS,
                f"button #{button_id} has no JS wiring")
        # Class / data-attribute button groups.
        for selector in (
                ".mode.scope[data-mode]", '".grade"',
                "[data-photo-mode]", ".draw-color",
                "[data-mastery]", "[data-sort]",
                "#test-kind-grid .test-kind",
                "[data-term-sep]", "[data-card-sep]"):
            self.assertIn(selector, JS)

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
            self.assertIn(flashdrill.__version__, top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
