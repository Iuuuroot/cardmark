"""v3.10.1 regression: stale-queue sync rebuild defers while
a sheet is open (sessionToken supersede), photo asset names
compare case-insensitively, legacy migration lexists-checks
dangling-symlink destinations and warns exactly once.
"""
import datetime
import json
import os
import pathlib
import re
import tempfile
import unittest

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOW = datetime.datetime(2026, 12, 28, 4, 40, 0)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class StaleRebuildDefers(unittest.TestCase):
    def test_rebuild_waits_for_sheet_and_supersedes(self):
        js = read("mobile", "app.js")
        branch = js[js.index("if (staleQueue"):]
        branch = branch[:branch.index("// Queue still belongs")]
        # close/start/toast live inside the deferred closure,
        # guarded by the token captured after bumpSession()
        self.assertIn("const rebuildToken = sessionToken;", branch)
        self.assertIn(
            "if (rebuildToken !== sessionToken) return;", branch)
        closure = branch[branch.index("const rebuildStale"):]
        for needle in ("start();", "toast(t("):
            self.assertIn(needle, closure)
        self.assertIn(
            "afterFeedbackPause(0, anySheetOpen, rebuildStale)",
            branch)
        # nothing rebuilds eagerly before the defer decision
        before = branch[:branch.index("const rebuildStale")]
        self.assertNotIn("start();", before)
        # v3.10.2: game pages close immediately, before defer
        self.assertIn("closeMatch()", before)


class PhotoNameCaseInsensitive(unittest.TestCase):
    def test_upper_case_twin_forces_counter(self):
        stamp = NOW.strftime("%Y%m%d-%H%M%S")
        existing = [f"Cat-{stamp}.JPG"]
        self.assertEqual(
            app.photo_asset_name("cat.jpg", NOW, existing),
            f"cat-{stamp}-2.jpg")

    def test_mixed_case_counter_chain(self):
        stamp = NOW.strftime("%Y%m%d-%H%M%S")
        existing = [f"CAT-{stamp}.jpg", f"Cat-{stamp}-2.JPG"]
        self.assertEqual(
            app.photo_asset_name("cat.jpg", NOW, existing),
            f"cat-{stamp}-3.jpg")

    def test_unrelated_existing_unchanged(self):
        stamp = NOW.strftime("%Y%m%d-%H%M%S")
        self.assertEqual(
            app.photo_asset_name("cat.jpg", NOW, ["dog.jpg"]),
            f"cat-{stamp}.jpg")


class DanglingSymlinkMigration(unittest.TestCase):
    def _dirs(self, tmp):
        env = {"XDG_DATA_HOME": tmp}
        new = app.app_data_dir(env=env, platform="linux",
                               home=pathlib.Path(tmp))
        legacy = app.app_data_dir(env=env, platform="linux",
                                  home=pathlib.Path(tmp),
                                  name=app.LEGACY_APP_NAME)
        return env, new, legacy

    def _setup_dangling(self, tmp):
        env, new, legacy = self._dirs(tmp)
        legacy.mkdir(parents=True)
        new.mkdir(parents=True)
        (legacy / "stats.json").write_text("{}", encoding="utf-8")
        dest = new / "stats.json"
        try:
            dest.symlink_to(new / "gone.json")
        except OSError:
            self.skipTest("symlinks unavailable")
        return env, new, legacy, dest

    def test_warns_once_keeps_link_then_migrates(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, new, _legacy, dest = self._setup_dangling(tmp)
            warnings = []
            copied = app.migrate_legacy_data(
                env=env, platform="linux", home=pathlib.Path(tmp),
                warnings=warnings)
            self.assertEqual(copied, [])
            self.assertEqual(warnings, [str(dest)])
            self.assertTrue(dest.is_symlink())  # kept untouched
            self.assertFalse(dest.exists())
            # second launch: silent, still kept
            warnings2 = []
            app.migrate_legacy_data(
                env=env, platform="linux", home=pathlib.Path(tmp),
                warnings=warnings2)
            self.assertEqual(warnings2, [])
            self.assertTrue(dest.is_symlink())
            # user removes the link: next launch migrates
            dest.unlink()
            copied = app.migrate_legacy_data(
                env=env, platform="linux", home=pathlib.Path(tmp),
                warnings=[])
            self.assertEqual(copied, ["stats.json"])
            self.assertEqual(dest.read_text(encoding="utf-8"), "{}")

    def test_no_warnings_list_does_not_consume_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, new, _legacy, dest = self._setup_dangling(tmp)
            app.migrate_legacy_data(
                env=env, platform="linux", home=pathlib.Path(tmp))
            self.assertTrue(dest.is_symlink())
            warnings = []
            app.migrate_legacy_data(
                env=env, platform="linux", home=pathlib.Path(tmp),
                warnings=warnings)
            self.assertEqual(warnings, [str(dest)])

    def test_junk_record_heals_to_one_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, new, _legacy, dest = self._setup_dangling(tmp)
            (new / app._MIGRATION_WARNED_NAME).write_text(
                "not json", encoding="utf-8")
            warnings = []
            app.migrate_legacy_data(
                env=env, platform="linux", home=pathlib.Path(tmp),
                warnings=warnings)
            self.assertEqual(warnings, [str(dest)])
            record = json.loads(
                (new / app._MIGRATION_WARNED_NAME).read_text(
                    encoding="utf-8"))
            self.assertEqual(record, ["stats.json"])

    def test_gui_surfaces_warning_once(self):
        src = read("flashdrill_app.py")
        self.assertIn('"migration_dangling"', src)
        self.assertIn("migration_warnings", src)
        # both languages carry the string
        self.assertEqual(src.count('"migration_dangling":'), 2)


class VersionAndRules(unittest.TestCase):
    def test_version_and_changelog(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'__version__ = "{_V}"',
                      read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertIn(f'app_version: "{_V}"', js)
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        head = read("CHANGELOG.md").split("## [3.10.0]")[0]
        self.assertIn("## [3.10.3]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)
        for name in ("build-exe.yml", "build-apk.yml"):
            body = read(".github", "workflows", name)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, name)
            self.assertIn("牌組封面＋今日推薦", body)

    def test_rules_kept(self):
        css = read("mobile", "style.css")
        self.assertIn("html,body{overflow-x:clip}", css)
        self.assertIn("--icon-chip:36px", css)
        self.assertIn("--bg:#ffffff", css)


if __name__ == "__main__":
    unittest.main()
