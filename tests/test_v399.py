"""v3.9.9 regression: dead #browser-page selector, scenario-4
pins, afterFeedbackPause once/throw guard, overlay-deferred
cross-tab sync settling with typed focus/speech refresh,
legacy migration temp/TOCTOU hardening, photo counter races.
"""
import json
import os
import pathlib
import re
import subprocess
import tempfile
import threading
import time
import unittest
from datetime import datetime
from unittest import mock

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 28, 3, 30, 0)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def node(expr):
    code = (
        "const m=require(%s);"
        "console.log(JSON.stringify(%s));"
        % (json.dumps(str(ROOT / "mobile" / "app.js")), expr))
    out = subprocess.run(["node", "-e", code], capture_output=True,
                         text=True, timeout=30)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


TIMERS = (
    "let now=0;const queue=[];"
    "const timers={setTimeout:(cb,ms)=>queue.push([now+ms,cb])};"
    "const run=(until)=>{queue.sort((a,b)=>a[0]-b[0]);"
    "while(queue.length&&queue[0][0]<=until){"
    "const [t,cb]=queue.shift();now=t;cb();"
    "queue.sort((a,b)=>a[0]-b[0]);}};")


class DeadSelectorAndScenario4Pins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")
        cls.html = read("mobile", "index.html")

    def test_no_browser_page_anywhere(self):
        self.assertNotIn("browser-page", self.js)
        self.assertNotIn("browser-page", self.html)
        # the real browser overlay is a sheet, covered by suffix
        self.assertIn('id="browser-sheet"', self.html)

    def test_any_sheet_open_selector_covers_every_overlay(self):
        body = self.js[self.js.index("function anySheetOpen()"):]
        body = body[:body.index("function cycleScope")]
        self.assertIn('[id$="-sheet"], #sheet, #stats-page,', body)
        self.assertIn("#match-page, #blocks-page, #sprint-page", body)
        # every overlay id in the markup is covered by the
        # selector: *-sheet by suffix, the rest named exactly
        overlay_ids = re.findall(
            r'id="([a-z-]+-(?:sheet|page)|sheet)"', self.html)
        self.assertGreater(len(overlay_ids), 15)
        for oid in overlay_ids:
            covered = oid.endswith("-sheet") or f"#{oid}" in body
            self.assertTrue(covered, oid)
        # and nothing named in the selector is dead
        for named in re.findall(r"#([a-z-]+)", body):
            self.assertIn(f'id="{named}"', self.html, named)

    def test_stats_shortcut_selector_has_no_dead_id(self):
        at = self.js.index('action === "stats"')
        body = self.js[at:at + 700]
        self.assertNotIn("browser-page", body)
        for named in re.findall(r"#([a-z-]+)", body):
            self.assertIn(f'id="{named}"', self.html, named)

    def test_esc_order_pinned(self):
        at = self.js.index('if (action === "close")')
        body = self.js[at:at + 5200]
        order = re.findall(r'\["([a-z-]+)",', body)
        # topmost first: confirm/shortcuts before content
        # sheets, browser before its More launcher, add/edit
        # sheet last
        self.assertEqual(order[0], "confirm-sheet")
        self.assertLess(order.index("browser-sheet"),
                        order.index("more-sheet"))
        # v3.10.12: Esc closes focus-stack topmost first; the
        # fixed list remains only as page fallback
        self.assertIn("sheetFocusStack.length - 1", body)
        self.assertIn('"stats-page"', body)
        self.assertEqual(order[-1], "sheet")
        # every Esc-closable id exists in the markup
        for oid in order:
            self.assertIn(f'id="{oid}"', self.html, oid)
        # hidden/closing sheets are skipped, not closed twice
        self.assertIn('!$(id).hidden &&', body)
        self.assertIn('!$(id).classList.contains("closing")', body)

    def test_backdrop_handlers_pin_shell_itself(self):
        # backdrop dismissal only when the tap lands on the
        # shell, never on card content bubbling up
        targets = re.findall(r'e\.target === \$\("([a-z-]+)"\)',
                             self.js)
        self.assertGreaterEqual(len(targets), 10)
        for oid in targets:
            self.assertIn(f'id="{oid}"', self.html, oid)


class FeedbackPauseOnceThrow(unittest.TestCase):
    def test_duplicate_timer_fire_commits_once(self):
        got = node(
            "(()=>{const cbs=[];"
            "const timers={setTimeout:(cb)=>cbs.push(cb)};"
            "let commits=0;"
            "m.afterFeedbackPause(950,()=>false,"
            "()=>commits++,timers);"
            "cbs[0]();cbs[0]();cbs[0]();"
            "return commits})()")
        self.assertEqual(got, 1)

    def test_blocked_check_throw_fails_open_once(self):
        got = node(
            "(()=>{" + TIMERS +
            "let commits=0;"
            "m.afterFeedbackPause(950,"
            "()=>{throw new Error('dom gone')},"
            "()=>commits++,timers);"
            "run(5000);return commits})()")
        self.assertEqual(got, 1)

    def test_commit_throw_propagates_and_never_retries(self):
        got = node(
            "(()=>{const cbs=[];"
            "const timers={setTimeout:(cb)=>cbs.push(cb)};"
            "let commits=0;let threw=0;"
            "m.afterFeedbackPause(950,()=>false,"
            "()=>{commits++;throw new Error('boom')},timers);"
            "try{cbs[0]()}catch(e){threw++}"
            "try{cbs[0]()}catch(e){threw++}"
            "return {commits,threw}})()")
        self.assertEqual(got, {"commits": 1, "threw": 1})

    def test_blocked_then_throw_still_commits_once(self):
        got = node(
            "(()=>{" + TIMERS +
            "let polls=0;let commits=0;"
            "m.afterFeedbackPause(950,()=>{polls++;"
            "if(polls<3)return true;"
            "throw new Error('gone')},"
            "()=>commits++,timers);"
            "run(5000);return {polls,commits}})()")
        self.assertEqual(got, {"polls": 3, "commits": 1})


class OverlaySyncDefer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")
        at = cls.js.index('window.addEventListener("storage"')
        cls.sync = cls.js[at:cls.js.index("serviceWorker", at)]

    def test_settle_defers_under_overlay(self):
        self.assertIn("const settleSync = () => {", self.sync)
        self.assertIn("if (anySheetOpen()) {", self.sync)
        self.assertIn(
            "afterFeedbackPause(0, anySheetOpen, settleSync)",
            self.sync)
        # a mode switch / newer sync supersedes the settle
        self.assertIn("const settleToken = sessionToken;",
                      self.sync)
        self.assertIn(
            "if (settleToken !== sessionToken) return;",
            self.sync)

    def test_advance_typed_refreshes_focus_and_speech(self):
        at = self.sync.index('"advance-typed"')
        body = self.sync[at:self.sync.index('"advance-test"', at)]
        self.assertIn('$("typed-input").focus();', body)
        self.assertIn('practiceKind === "spell"', body)
        self.assertIn("speakRaw(typed.expected)", body)
        self.assertIn('practiceKind === "dictation"', body)
        self.assertIn("speakDictation()", body)
        # render before focus/speech, like a normal advance
        self.assertLess(body.index("render();"),
                        body.index('$("typed-input").focus();'))


class LegacyToctouTmp(unittest.TestCase):
    def test_source_changed_mid_copy_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.md"
            dest = pathlib.Path(tmp) / "dest.md"
            src.write_text("original", encoding="utf-8")
            real_copy = app.shutil.copyfileobj

            def tamper(inp, out, *a, **k):
                real_copy(inp, out, *a, **k)
                src.write_text("rewritten longer", encoding="utf-8")

            with mock.patch.object(app.shutil, "copyfileobj",
                                   side_effect=tamper):
                with self.assertRaises(OSError):
                    app.atomic_copy_file(src, dest)
            self.assertFalse(dest.exists())
            self.assertEqual(
                [p.name for p in pathlib.Path(tmp).iterdir()],
                ["src.md"])

    def test_no_hardlink_fallback_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.md"
            dest = pathlib.Path(tmp) / "dest.md"
            src.write_text("new", encoding="utf-8")
            dest.write_text("keep", encoding="utf-8")
            with mock.patch.object(
                    app.os, "link",
                    side_effect=OSError("no hardlinks")):
                with self.assertRaises(FileExistsError):
                    app.atomic_copy_file(src, dest)
            self.assertEqual(dest.read_text(encoding="utf-8"),
                             "keep")

    def test_no_hardlink_fallback_still_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "src.md"
            dest = pathlib.Path(tmp) / "dest.md"
            src.write_text("data", encoding="utf-8")
            with mock.patch.object(
                    app.os, "link",
                    side_effect=OSError("no hardlinks")):
                app.atomic_copy_file(src, dest)
            self.assertEqual(dest.read_text(encoding="utf-8"),
                             "data")
            self.assertEqual(
                sorted(p.name for p in pathlib.Path(tmp).iterdir()),
                ["dest.md", "src.md"])

    def test_migration_skips_tmp_and_cleans_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            legacy = base / "md-flashdrill"
            new = base / "cardmark"
            legacy.mkdir()
            new.mkdir()
            (legacy / "stats.json").write_text("{}", encoding="utf-8")
            (legacy / "stats.json.abcd1234.tmp").write_text(
                "torn", encoding="utf-8")
            stale = new / "stats.json.zzzz9999.tmp"
            stale.write_text("old", encoding="utf-8")
            old = time.time() - 90000
            os.utime(stale, (old, old))
            fresh = new / "other.json.abcd1234.tmp"
            fresh.write_text("in flight", encoding="utf-8")
            env = {"XDG_DATA_HOME": str(base)}
            copied = app.migrate_legacy_data(
                env=env, platform="linux", home=base)
            self.assertEqual(copied, ["stats.json"])
            self.assertFalse(stale.exists())
            self.assertTrue(fresh.exists())
            self.assertFalse(
                (new / "stats.json.abcd1234.tmp").exists())


class PhotoCounterRace(unittest.TestCase):
    def test_concurrent_same_second_saves_all_land(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            photo = base / "cat.jpg"
            photo.write_bytes(b"\xff\xd8fake")
            deck = base / "deck.md"
            results, errors = [], []

            def save(n):
                try:
                    asset, _ = app.save_photo_card(
                        photo, deck, f"q{n}", "a", now=NOW)
                    results.append(asset.name)
                except BaseException as exc:  # noqa: BLE001
                    errors.append(exc)

            threads = [threading.Thread(target=save, args=(n,))
                       for n in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(errors, [])
            self.assertEqual(len(set(results)), 6)

    def test_clipboard_grab_claims_exclusively(self):
        class FakeImage:
            def convert(self, mode):
                return self

            def save(self, out, fmt):
                out.write(b"png")

        with tempfile.TemporaryDirectory() as tmp:
            first = app.grab_clipboard_image(
                grabber=lambda: FakeImage(),
                directory=pathlib.Path(tmp), now=NOW)
            second = app.grab_clipboard_image(
                grabber=lambda: FakeImage(),
                directory=pathlib.Path(tmp), now=NOW)
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertNotEqual(first, second)
            self.assertTrue(first.exists() and second.exists())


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
        head = read("CHANGELOG.md").split("## [3.9.8]")[0]
        self.assertIn("## [3.9.9]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)
        for name in ("build-exe.yml", "build-apk.yml"):
            body = read(".github", "workflows", name)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, name)

    def test_rules_kept(self):
        css = read("mobile", "style.css")
        js = read("mobile", "app.js")
        self.assertIn("html,body{overflow-x:clip}", css)
        self.assertIn("--icon-chip:36px", css)
        self.assertIn("--bg:#ffffff", css)
        self.assertIn("jf open huninn", css)
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)
        self.assertIn("MIT", read("LICENSE"))


if __name__ == "__main__":
    unittest.main()
