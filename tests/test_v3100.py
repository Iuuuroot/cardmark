"""v3.10.0 regression: TTS argv flag injection, copystat
special-bit mask, stale-temp re-verify (no mistaken delete),
placeholder rescue, anySheetOpen fail-open, typed/test
session card refresh, all busy flags settle in one pass.
"""
import json
import os
import pathlib
import re
import subprocess
import tempfile
import time
import unittest
from unittest import mock

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def node(expr):
    code = ("const m=require(%s);"
            "console.log(JSON.stringify(%s));"
            % (json.dumps(str(ROOT / "mobile" / "app.js")), expr))
    out = subprocess.run(["node", "-e", code], capture_output=True,
                         text=True, timeout=30)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class TtsFlagInjection(unittest.TestCase):
    def test_leading_dash_never_an_option(self):
        which = lambda name: "/usr/bin/" + name
        for platform in ("darwin", "linux"):
            argv, _env = app.tts_command(
                "-w /tmp/evil.wav hello", "en-US",
                platform=platform, which=which)
            self.assertFalse(argv[-1].startswith("-"), argv)
            self.assertIn("-w /tmp/evil.wav hello", argv[-1])
        argv, _env = app.tts_command(
            "-o/tmp/evil.aiff", "en-US", platform="darwin",
            which=which)
        self.assertFalse(argv[-1].startswith("-"), argv)

    def test_normal_text_unchanged(self):
        which = lambda name: "/usr/bin/" + name
        argv, _env = app.tts_command(
            "hello world", "en-US", platform="linux", which=which)
        self.assertEqual(argv[-1], "hello world")


class CopystatMask(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "POSIX modes")
    def test_special_bits_do_not_travel(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.json"
            dst = pathlib.Path(tmp) / "dst.json"
            src.write_text("{}", encoding="utf-8")
            os.chmod(src, 0o4755)  # setuid + rwxr-xr-x
            app.atomic_copy_file(src, dst, preserve_metadata=True)
            mode = dst.stat().st_mode & 0o7777
            self.assertEqual(mode & 0o7000, 0)
            self.assertEqual(mode & 0o777, 0o755)


class PlaceholderRescue(unittest.TestCase):
    def test_failed_replace_removes_placeholder(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.txt"
            dst = pathlib.Path(tmp) / "dst.txt"
            src.write_text("data", encoding="utf-8")
            real_link = os.link

            def no_link(a, b):
                raise OSError("no hardlinks")

            with mock.patch.object(app.os, "link", no_link), \
                    mock.patch.object(
                        app.os, "replace",
                        side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    app.atomic_copy_file(src, dst)
            self.assertFalse(dst.exists(),
                             "empty placeholder stranded dest")
            # retry after rescue succeeds
            app.atomic_copy_file(src, dst)
            self.assertEqual(dst.read_text(encoding="utf-8"),
                             "data")
            self.assertIsNotNone(real_link)


class StaleTmpNoMistakenDelete(unittest.TestCase):
    def test_symlink_lookalike_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            dest = base / "stats.json"
            target = base / "keep.txt"
            target.write_text("keep", encoding="utf-8")
            link = base / "stats.json.AbCd1234.tmp"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("symlinks unavailable")
            old = time.time() - 90000
            os.utime(target, (old, old))
            app._clean_stale_atomic_tmps(dest)
            self.assertTrue(link.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"),
                             "keep")

    def test_fresh_lookalike_kept_old_regular_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            dest = base / "stats.json"
            fresh = base / "stats.json.AbCd1234.tmp"
            fresh.write_text("mine", encoding="utf-8")
            app._clean_stale_atomic_tmps(dest)
            self.assertTrue(fresh.exists())
            old = time.time() - 90000
            os.utime(fresh, (old, old))
            app._clean_stale_atomic_tmps(dest)
            self.assertFalse(fresh.exists())


class MobileSyncHardening(unittest.TestCase):
    def test_any_sheet_open_fail_open(self):
        self.assertEqual(node(
            "[m.anySheetOpenFrom(null),"
            " m.anySheetOpenFrom('junk'),"
            " m.anySheetOpenFrom(42),"
            " m.anySheetOpenFrom([null,undefined]),"
            " m.anySheetOpenFrom([{hidden:false,closing:false}]),"
            " m.anySheetOpenFrom([{hidden:true,closing:false}])]"),
            [False, False, False, False, True, False])

    def test_typed_refresh_cards(self):
        out = node(
            "(()=>{const a={q:'Q1',a:'old',tags:[]};"
            "const b={q:'Q2',a:'two',tags:[]};"
            "const s=m.createTypedSession([a,b],'write');"
            "const fresh={q:'Q1',a:'new',tags:[]};"
            "const byId=new Map([[m.cardId(a),fresh]]);"
            "const n=s.refreshCards(byId);"
            "return [n,s.current.a,s.expected,"
            "s.refreshCards(null)];})()")
        self.assertEqual(out, [1, "new", "new", 0])

    def test_test_refresh_cards(self):
        out = node(
            "(()=>{const a={q:'Q1',a:'old',tags:[]};"
            "const paper=m.buildTestPaper([a],1,['written']);"
            "const s=m.createTestSession(paper);"
            "const fresh={q:'Q1',a:'new',tags:[]};"
            "const n=s.refreshCards("
            "new Map([[m.cardId(a),fresh]]));"
            "return [n,s.current.card.a];})()")
        self.assertEqual(out, [1, "new"])

    def test_both_busy_actions_present(self):
        self.assertEqual(node(
            "m.storageSyncPendingActions("
            "{mcAnswered:true,typedBusy:true,testBusy:true})"),
            ["reset-choice", "advance-typed", "advance-test"])
        js = read("mobile", "app.js")
        settle = js[js.index("const settleSync"):]
        settle = settle[:settle.index("if (anySheetOpen())")]
        # no early return inside the action loop strands a flag
        self.assertNotIn("return;", settle.split("for (const")[1])
        self.assertIn("typed.refreshCards(byId)", settle)
        self.assertIn("test.refreshCards(byId)", settle)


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
        head = read("CHANGELOG.md").split("## [3.9.9]")[0]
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
