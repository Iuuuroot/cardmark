"""v3.10.2 regression: game pages close immediately on a
stale-queue sync (only start/toast defer), atomic writes
refuse symlink loops (ELOOP, link kept), import fields
clean display-unsafe controls (desktop + mobile), Learn
session refreshCards, mobile speechText control parity.
"""
import errno
import pathlib
import tempfile
import unittest

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class GamePagesCloseImmediately(unittest.TestCase):
    def test_close_eager_start_toast_deferred(self):
        js = read("mobile", "app.js")
        branch = js[js.index("if (staleQueue"):]
        branch = branch[:branch.index("// Queue still belongs")]
        before = branch[:branch.index("const rebuildStale")]
        for needle in ("closeMatch()", "closeBlocks()",
                       "closeSprint()"):
            self.assertIn(needle, before)
        self.assertNotIn("start();", before)
        closure = branch[branch.index("const rebuildStale"):]
        self.assertIn("start();", closure)
        self.assertIn("toast(t(", closure)
        self.assertNotIn("closeMatch()", closure)
        self.assertIn(
            "afterFeedbackPause(0, anySheetOpen, rebuildStale)",
            branch)


class SymlinkLoopRefused(unittest.TestCase):
    def _loop(self, tmp, name):
        p = pathlib.Path(tmp) / name
        try:
            p.symlink_to(p)
        except OSError:
            self.skipTest("symlinks unavailable")
        return p

    def test_app_writer_keeps_loop_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self._loop(tmp, "loop.json")
            with self.assertRaises(OSError) as ctx:
                app.atomic_write_text(p, "hi")
            self.assertEqual(ctx.exception.errno, errno.ELOOP)
            self.assertTrue(p.is_symlink())

    def test_core_writer_keeps_mutual_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = pathlib.Path(tmp) / "a.json"
            b = pathlib.Path(tmp) / "b.json"
            try:
                a.symlink_to(b)
                b.symlink_to(a)
            except OSError:
                self.skipTest("symlinks unavailable")
            with self.assertRaises(OSError) as ctx:
                flashdrill._atomic_write_text(a, "hi")
            self.assertEqual(ctx.exception.errno, errno.ELOOP)
            self.assertTrue(a.is_symlink() and b.is_symlink())

    def test_dangling_still_creates_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "real.json"
            link = pathlib.Path(tmp) / "link.json"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("symlinks unavailable")
            app.atomic_write_text(link, "hi")
            self.assertTrue(link.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"),
                             "hi")


class ImportCleansControls(unittest.TestCase):
    def test_desktop_field(self):
        dirty = "a\x00b\x1b[31mc\u202ed"
        cleaned = flashdrill._clean_import_field(dirty)
        for ch in ("\x00", "\x1b", "\u202e"):
            self.assertNotIn(ch, cleaned)
        self.assertIn("\ufffd", cleaned)

    def test_desktop_html_path_and_tab_kept(self):
        cleaned = flashdrill._clean_import_field(
            "<b>x</b>\x07\ty")
        self.assertNotIn("\x07", cleaned)
        self.assertIn("\t", cleaned)

    def test_mobile_field_and_speech(self):
        js = read("mobile", "app.js")
        self.assertIn("DISPLAY_UNSAFE_RE", js)
        field = js[js.index("function cleanImportField"):]
        field = field[:field.index("function parseImportText")]
        self.assertIn("DISPLAY_UNSAFE_RE", field)
        speech = js[js.index("function speechText"):]
        speech = speech[:speech.index("function detectSpeech")]
        self.assertIn("DISPLAY_UNSAFE_RE", speech)


class LearnRefresh(unittest.TestCase):
    def test_refresh_cards_and_settle_wiring(self):
        js = read("mobile", "app.js")
        learn = js[js.index("function createLearnSession"):]
        learn = learn[:learn.index("function matchBoard")]
        self.assertIn("refreshCards(byId)", learn)
        self.assertIn("session.pool", learn)
        settle = js[js.index("const settleSync"):]
        settle = settle[:settle.index("if (anySheetOpen())")]
        self.assertIn("learn.refreshCards(byId)", settle)
        self.assertIn("learnQuestion = learn.question()",
                      settle)


class VersionAndRules(unittest.TestCase):
    def test_version_3102(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(_V, read("package.json"))
        self.assertIn(f"cardmark-v{_V}",
                      read("mobile", "sw.js"))
        self.assertIn("## [3.10.3]", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
