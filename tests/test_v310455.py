"""v3.10.455: keyboard/IME re-check — Enter never misfires.

Holding Enter repeats keydown.  Only the global shortcuts
ignored repeats, so a held Enter in the typed answer
submitted card after card and a held Enter on a confirm
field clicked save repeatedly.  The shared IME guard now
swallows repeat Enter (phone) and desktop text fields get
the custom controls' repeat guard.  Plan fields and the
test count were the last single-line fields where Enter
did nothing; Enter confirms them, still IME-safe.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class KeyboardRecheck(unittest.TestCase):
    def test_repeat_enter_swallowed_by_shared_guard(self):
        guard = JS[JS.index("function imeOwnsKey"):]
        guard = guard[:guard.index("\n}\n")]
        self.assertIn('e.key === "Enter" && e.repeat', guard)
        # Every Enter surface routes through imeKey, so the
        # one guard covers typed/blocks/sprint/search/palette
        # and the confirm fields.
        self.assertGreaterEqual(JS.count("imeKey(e)"), 8)

    def test_last_enter_fields_confirm(self):
        for pair in (("plan-target", "plan-save"),
                     ("plan-daily-new", "plan-save"),
                     ("plan-daily-review", "plan-save"),
                     ("test-count", "test-start")):
            self.assertIn(
                f'enterConfirms("{pair[0]}", "{pair[1]}")', JS)

    def test_desktop_fields_repeat_guarded(self):
        entry = APP[APP.index("class RoundedEntry"):]
        entry = entry[:entry.index("class RoundedPopover")]
        self.assertIn("attach_repeat_guard(self.entry,", entry)
        self.assertIn('("<Return>", "<KP_Enter>")', entry)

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
