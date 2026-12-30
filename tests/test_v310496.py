"""v3.10.496: remote lock re-checked, a lock cannot
outlive its heartbeat.

A tab whose clock runs ahead (or a damaged record) could
publish an expiry hours or years out, locking every other
tab long after it died; the expiry clamps to one TTL past
the last heartbeat seen, and the owner's 5s heartbeat
re-extends a live lock.  A crashed tab's per-tab key also
sat in storage forever, one more dead record per crash;
expired or unreadable foreign records are cleaned up on
read (never our own key).  Republishing the same kind on
every render wrote storage and woke every other tab on
every tap; it is throttled to heartbeat cadence, while a
kind change or unlock still goes out at once.  Restored
from the back/forward cache, the tab republishes its lock
and re-reads the others' at once.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310496RemoteLock(unittest.TestCase):
    def test_expiry_clamped_to_one_ttl(self):
        js = read("mobile", "app.js")
        parse = js.split("function parseAssessmentLockRecord")[1]
        parse = parse.split("function pickRemoteAssessmentLock")[0]
        self.assertIn("at + ASSESSMENT_LOCK_TTL_MS", parse)
        self.assertIn("Math.min(expiresAt,", parse)

    def test_dead_foreign_records_cleaned(self):
        js = read("mobile", "app.js")
        read_lock = js.split("function readRemoteAssessmentLock")[1]
        read_lock = read_lock.split("function localAssessmentLock")[0]
        self.assertIn("key !== OWN_ASSESSMENT_KEY", read_lock)
        self.assertIn("localStorage.removeItem(key)", read_lock)
        # Keys are collected before any removal, so removing
        # one cannot shift the walk past the next.
        self.assertIn("keys.push(key)", read_lock)

    def test_publish_throttled_and_bfcache_republishes(self):
        js = read("mobile", "app.js")
        publish = js.split("function publishAssessmentLock")[1]
        publish = publish.split('window.addEventListener("pagehide"')[0]
        self.assertIn("Date.now() - lastLockPublishAt < 5000",
                      publish)
        # Only a successful write moves the throttle clock,
        # so a failed write retries on the next render.
        self.assertIn("lastLockPublishAt = Date.now();", publish)
        show = js.split('window.addEventListener("pageshow", (e)')[1]
        show = show[:400]
        self.assertIn("if (!e.persisted) return;", show)
        self.assertIn(
            "remoteAssessmentLock = readRemoteAssessmentLock();",
            show)
        self.assertIn("publishAssessmentLock();", show)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
