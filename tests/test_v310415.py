"""v3.10.415: offline / PWA in plain words."""
import json
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class OfflinePwa(unittest.TestCase):
    def test_offline_copy_plain_bilingual(self):
        self.assertIn("現在沒網路 — 牌組和練習照常可用", JS)
        self.assertIn("只有 Gemini 自動做卡需要網路", JS)
        self.assertIn("No network right now", JS)
        self.assertNotIn("已快取的內容", JS)
        self.assertNotIn("cached content still works", JS)
        self.assertIn("沒網路也能練了", JS)

    def test_update_check_and_once_with_button(self):
        self.assertIn("function updateCheckDue", JS)
        self.assertIn("swReg.update()", JS)
        self.assertIn('"visibilitychange"', JS)
        self.assertIn('window.addEventListener("online", () => {', JS)
        # Pending notice (v3.10.497: re-shown on return, not
        # told exactly once), real reload button, never forced.
        self.assertIn("let updatePending = false", JS)
        self.assertIn('toast(t("updateReady"), t("updateNow")', JS)
        self.assertIn("location.reload()", JS)
        self.assertNotIn("重新開啟 App 就會更新", JS)
        # First-install note gates on register-time controller.
        self.assertIn('worker.state === "activated" &&\n                       !hadController', JS)

    def test_manifest_not_portrait_locked(self):
        manifest = json.loads(
            (ROOT / "mobile/manifest.json").read_text())
        self.assertEqual(manifest["orientation"], "any")
        self.assertIn("offline", manifest["description"])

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
