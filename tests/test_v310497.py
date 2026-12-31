"""v3.10.497: PWA update re-checked, a missed update
notice comes back.

The update toast expired like any toast but was told
exactly once: miss it and the resumed PWA stayed on the
old version with no way to update, and a second newer
version was never announced.  It stays pending now,
queues behind other toasts, and re-shows on return.
Registration was one shot (retry listeners attached only
after success); failures retry in five minutes.  The
worker intercepted every same-origin GET, stored fresh
shell assets into the old version's cache, and failed
offline on an evicted entry while the previous complete
cache sat unused.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310497PwaUpdate(unittest.TestCase):
    def test_notice_pending_not_one_shot(self):
        js = read("mobile", "app.js")
        self.assertNotIn("let updateTold", js)
        self.assertIn("let updatePending = false", js)
        self.assertIn("function updateTellPlan", js)
        self.assertIn("if (updatePending) tellUpdate();", js)
        # Queues behind, and re-queues when replaced.
        self.assertIn("toastPendingAction", js)
        self.assertIn('toastKind === "update"', js)

    def test_failures_retry_in_five_minutes(self):
        js = read("mobile", "app.js")
        self.assertIn("const UPDATE_RETRY_MS = 5 * 60 * 1000", js)
        self.assertIn("function updateRetryAt", js)
        self.assertIn("swReg.update().catch(retryLater)", js)
        self.assertIn('worker.state === "redundant"', js)
        # Listeners attach before registration succeeds:
        # maybeCheck/tryRegister are wired outside the
        # register promise.
        block = js.split('if ("serviceWorker" in navigator')[1]
        self.assertLess(
            block.index('document.addEventListener('
                        '"visibilitychange"'),
            block.index("maybeCheck();\n  }"))
        self.assertIn("const tryRegister = () => {", block)

    def test_worker_scope_and_cache_hygiene(self):
        sw = read("mobile", "sw.js")
        self.assertIn("function shellRel(url)", sw)
        self.assertIn("if (rel === null) return;", sw)
        # Fresh shell assets are served, not stored into
        # this version's cache; non-shell still caches.
        self.assertIn("if (!isShell && !ranged && res.ok", sw)
        # Evicted entry falls back to a previous cache.
        self.assertIn("function matchShell(request)", sw)
        self.assertIn('k.startsWith("cardmark-")', sw)
        # Failed non-core fill / runtime put never rejects.
        self.assertIn("() => url);", sw)
        self.assertIn(".catch(() => {});", sw)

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
            top = [line for line in notes.splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{f.__version__} —", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
