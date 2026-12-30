"""v3.10.417: keyboard / IME Enter safety."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ImeEnter(unittest.TestCase):
    def test_safari_confirming_enter_guarded(self):
        # Safari ends composition before the confirming
        # Enter keydown: imeOwnsKey treats an Enter within
        # 50ms of compositionend as IME-owned.
        self.assertIn("function imeOwnsKey(e,", JS)
        self.assertIn("compositionEndedAgoMs < 50", JS)
        self.assertIn(
            'document.addEventListener("compositionend"', JS)
        self.assertIn("imeOwnsKey,", JS)  # exported for tests

    def test_every_enter_handler_uses_guard(self):
        # Deck rename used to check only isComposing (no
        # 229, no Safari case); now all handlers share imeKey.
        self.assertNotIn("!e.isComposing", JS)
        self.assertGreaterEqual(JS.count("imeKey(e)"), 9)

    def test_enter_confirms_fields(self):
        for pair in (("folder-name", "folder-create"),
                     ("browser-tag", "browser-add-tag"),
                     ("goal-input", "goal-save"),
                     ("scheduler-retention", "goal-save"),
                     ("exam-count", "exam-start"),
                     ("exam-minutes", "exam-start")):
            self.assertIn(
                f'enterConfirms("{pair[0]}", "{pair[1]}")', JS)
            self.assertIn("enterkeyhint=", HTML)
        # Desktop twins: folder create, bulk tag, retention.
        self.assertIn(
            'name_entry.bind("<Return>", '
            'lambda _e: create() or "break")', APP)
        self.assertIn("tag_entry.bind(\"<Return>\"", APP)
        self.assertIn("retention_entry.bind(\"<Return>\"", APP)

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
