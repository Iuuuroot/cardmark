"""v3.10.422: save-failure recovery in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class SaveRecovery(unittest.TestCase):
    def test_mobile_failed_save_retries_on_return(self):
        self.assertIn("function saveRetryDue(failed, hidden)", JS)
        self.assertIn("saveFailed = true;", JS)
        self.assertIn("saveFailed = false;", JS)
        self.assertIn(
            "saveRetryDue(saveFailed, document.hidden)", JS)
        self.assertIn('window.addEventListener("online"', JS)

    def test_mobile_unsaved_gemini_key_says_so(self):
        # Both languages explain the key was not saved and
        # give the next step; the warning fires once.
        self.assertIn("Key 沒存下來", JS)
        self.assertIn("The key was not saved", JS)
        self.assertIn('toast(t("geminiKeySaveFail"))', JS)
        self.assertIn("keyInput._saveWarned", JS)

    def test_desktop_warns_once_per_episode(self):
        self.assertIn("def _warn_save_failed(self)", APP)
        self.assertIn("self._save_fail_warned = False", APP)
        # Call sites go through the once-only helper; only
        # _on_close still flashes directly (every attempt).
        self.assertGreaterEqual(APP.count("self._warn_save_failed()"), 8)
        self.assertEqual(
            APP.count('self._flash_summary(self._t("save_failed")'), 2)
        # Plain next steps, both languages.
        self.assertIn("先不要關閉", APP)
        self.assertIn("do not close yet", APP)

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
