"""v3.10.2 regression: cross-tab deadlock + atomic side effects.

A storage sync during the feedback pause cancels the pending
commit (session token bump); the answered/busy flags must be
reset/settled or MC/Learn/Test/typed screens deadlock.  All
three pending commits carry the token guard.  Desktop:
migration/photo copies are atomic and never overwrite,
read-only files are refused, special bits are dropped, new
exports are 0o644, hardlink breakage is documented behaviour.
"""
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class CrossTabPending(unittest.TestCase):
    def test_storage_sync_settles_pending(self):
        js = read("mobile", "app.js")
        sync = js[js.index('window.addEventListener("storage"'):]
        sync = sync[:sync.index("serviceWorker")]
        self.assertIn("storageSyncPendingActions(", sync)
        self.assertIn('"reset-choice"', js)
        self.assertIn("mcAnswered = false", sync)
        self.assertIn("typedBusy = false", sync)
        self.assertIn("testBusy = false", sync)
        self.assertIn("finishTyped()", sync)
        self.assertIn("showTestItem()", sync)

    def test_all_pending_commits_token_guarded(self):
        js = read("mobile", "app.js")
        # MC + typed + test-written capture and check the token.
        self.assertEqual(js.count("const tokenAtAnswer = sessionToken"),
                         3)
        self.assertEqual(
            js.count("if (tokenAtAnswer !== sessionToken) return;"), 4)


class AtomicCopy(unittest.TestCase):
    def test_copy_never_overwrites_and_no_temp_left(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.bin"
            dest = pathlib.Path(tmp) / "dest.bin"
            src.write_bytes(b"new")
            dest.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                app.atomic_copy_file(src, dest)
            self.assertEqual(dest.read_bytes(), b"keep")
            self.assertEqual(
                sorted(p.name for p in pathlib.Path(tmp).iterdir()),
                ["dest.bin", "src.bin"])

    def test_copy_failure_leaves_no_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.bin"
            dest = pathlib.Path(tmp) / "dest.bin"
            src.write_bytes(b"data")
            with mock.patch.object(
                    app.shutil, "copyfileobj",
                    side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    app.atomic_copy_file(src, dest)
            self.assertFalse(dest.exists())
            self.assertEqual(
                [p.name for p in pathlib.Path(tmp).iterdir()],
                ["src.bin"])

    def test_copy_preserves_metadata_and_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.md"
            dest = pathlib.Path(tmp) / "sub" / "dest.md"
            src.write_text("Q: a?\n", encoding="utf-8")
            os.chmod(src, 0o640)
            app.atomic_copy_file(src, dest, preserve_metadata=True)
            self.assertEqual(dest.read_text(encoding="utf-8"),
                             "Q: a?\n")
            if os.name != "nt":
                self.assertEqual(os.stat(dest).st_mode & 0o777, 0o640)
            asset = pathlib.Path(tmp) / "asset.png"
            app.atomic_copy_file(src, asset)
            if os.name != "nt":
                self.assertEqual(os.stat(asset).st_mode & 0o777, 0o644)

    def test_no_in_place_copy_in_app(self):
        src = read("flashdrill_app.py")
        self.assertNotIn("shutil.copy2(", src)
        self.assertNotIn("shutil.copyfile(", src)


class AtomicSideEffects(unittest.TestCase):
    def test_readonly_refused_both_writers(self):
        with tempfile.TemporaryDirectory() as tmp:
            for write in (app.atomic_write_text,
                          flashdrill._atomic_write_text):
                target = pathlib.Path(tmp) / "deck.md"
                target.write_text("keep\n", encoding="utf-8")
                os.chmod(target, 0o444)
                try:
                    with self.assertRaises(PermissionError):
                        write(target, "lost\n")
                    self.assertEqual(
                        target.read_text(encoding="utf-8"), "keep\n")
                finally:
                    os.chmod(target, 0o644)

    def test_special_bits_dropped(self):
        if os.name == "nt":
            self.skipTest("POSIX modes only")
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "deck.md"
            target.write_text("old\n", encoding="utf-8")
            os.chmod(target, 0o4644)  # setuid + 644
            if not os.stat(target).st_mode & 0o4000:
                self.skipTest("setuid bit not honoured here")
            app.atomic_write_text(target, "new\n")
            self.assertEqual(os.stat(target).st_mode & 0o7777, 0o644)

    def test_new_export_mode_shareable(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "export.csv"
            app.atomic_write_text(target, "a,b\n",
                                  new_file_mode=0o644)
            if os.name != "nt":
                self.assertEqual(os.stat(target).st_mode & 0o777, 0o644)
            private = pathlib.Path(tmp) / "stats.json"
            app.atomic_write_text(private, "{}\n")
            if os.name != "nt":
                self.assertEqual(
                    os.stat(private).st_mode & 0o777, 0o600)

    def test_hardlink_breaks_documented(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "deck.md"
            other = pathlib.Path(tmp) / "alias.md"
            target.write_text("old\n", encoding="utf-8")
            try:
                os.link(target, other)
            except OSError:
                self.skipTest("hardlinks unavailable")
            app.atomic_write_text(target, "new\n")
            self.assertEqual(target.read_text(encoding="utf-8"),
                             "new\n")
            # Documented: the other name keeps the old content.
            self.assertEqual(other.read_text(encoding="utf-8"),
                             "old\n")


class Version(unittest.TestCase):
    def test_version_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f'const CACHE = "cardmark-v{_V}"',
                      read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{_V} —", notes)
            self.assertIn("牌組封面＋今日推薦", notes)


if __name__ == "__main__":
    unittest.main()
