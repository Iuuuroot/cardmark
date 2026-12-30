"""v3.10.457: error recovery re-check — banner priority.

One recovery banner serves corrupt-held / corrupt /
storage / runtime, but any later notice replaced the
current one: a stray runtime error took the banner from
"damaged data is not backed up yet, saves paused" (or
storage-full) and then auto-dismissed, so the warning
that still needed action vanished; a storage warning
likewise took the held-data banner and its export/reset
buttons.  Lower notices now wait behind a higher one
(important ones queue and show next), and exporting the
damaged data no longer toasts the print-file message.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class RecoveryBannerPriority(unittest.TestCase):
    def test_priority_guard_wired(self):
        self.assertIn("function recoveryNoticeWins", JS)
        self.assertIn("function recoveryNoticeQueued", JS)
        block = JS[JS.index("function showRecoveryNotice"):]
        block = block[:block.index("function showPending")]
        self.assertIn(
            "recoveryNoticeWins(recoveryKindShown, kind)",
            block)
        self.assertIn("recoveryPendingKind = kind", block)
        # A displaced important notice waits its turn.
        self.assertIn(
            "recoveryPendingKind = recoveryKindShown", block)

    def test_pending_shows_next_and_storage_clears(self):
        self.assertIn("function showPendingRecoveryNotice",
                      JS)
        # Dismiss / auto-dismiss / reset all advance queue.
        self.assertGreaterEqual(
            JS.count("showPendingRecoveryNotice();"), 3)
        # A queued storage warning goes stale on save.
        self.assertIn(
            'if (recoveryPendingKind === "storage")', JS)

    def test_damaged_export_says_what_it_did(self):
        self.assertIn('toast(t("recoveryExported"))', JS)
        self.assertEqual(JS.count("recoveryExported:"), 2)
        # Only the real print export uses the print toast.
        self.assertEqual(JS.count('toast(t("printExported"))'),
                         1)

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
