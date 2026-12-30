"""v3.10.449: toast messages never cover / hollow out.

The phone toast pill is pointer-events:none so it cannot
block the controls under it, but that also made its own
button (Undo delete, Update now) untappable.  A plain
toast could also erase a button toast before it was
tapped.  Desktop cut long guidance to one truncated line
with a fixed dwell.
"""
import pathlib
import unittest

import flashdrill
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class ToastButtonTappable(unittest.TestCase):
    def test_only_button_takes_taps_while_showing(self):
        tail = CSS[CSS.index("v3.10.449"):]
        self.assertIn(
            "#toast.show .toast-action{pointer-events:auto}",
            tail)
        # The pill itself still cannot block buttons under it.
        self.assertIn("pointer-events:none", CSS)
        # Hidden toast: no invisible keyboard/SR stop.
        self.assertIn("#toast{visibility:hidden;", tail)
        self.assertIn("#toast.show{visibility:visible;", tail)

    def test_plain_toast_waits_behind_button_toast(self):
        self.assertIn("function toastShouldQueue(", JS)
        self.assertIn("toastPending = msg;", JS)
        self.assertIn("function showToastNow(", JS)
        self.assertIn("function toastHoldMs(", JS)
        # Undo / Update-now callers still pass an action.
        self.assertIn('t("undoDelete")', JS)
        self.assertIn('t("updateNow")', JS)


class DesktopToastReadable(unittest.TestCase):
    def test_duration_grows_with_length(self):
        self.assertEqual(app.toast_duration("info", "Saved"),
                         4000)
        long = "x" * 90
        self.assertGreater(app.toast_duration("info", long),
                           8000)
        self.assertGreaterEqual(
            app.toast_duration("error", long),
            app.toast_duration("info", long))
        queued = app.toast_duration("info", long, queued=True)
        self.assertLess(queued, app.toast_duration("info", long))
        self.assertGreaterEqual(queued, app.TOAST_QUEUED_MS)

    def test_wrap_instead_of_truncate(self):
        measure = lambda s: len(s) * 7  # noqa: E731
        self.assertEqual(app.toast_wrap("short", 200, measure),
                         ["short"])
        lines = app.toast_wrap("word " * 30, 140, measure)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[-1].endswith("…"))
        cjk = app.toast_wrap(
            "這是一個很長的中文提示訊息告訴你下一步要怎麼做"
            "才不會把資料弄丟請先備份", 140, measure)
        self.assertGreater(len(cjk), 1)
        self.assertEqual("".join(cjk),
                         "這是一個很長的中文提示訊息告訴你下一步"
                         "要怎麼做才不會把資料弄丟請先備份")
        path = app.toast_wrap(
            "/very/long/path/to/some/backup/file.json please",
            140, measure)
        self.assertNotIn("/ v", " ".join(path))
        self.assertEqual(app.toast_wrap("", 140, measure), [""])
        # Wiring: pill wraps, old truncation loop is gone.
        self.assertIn("lines = toast_wrap(", APP)
        self.assertNotIn('label = label[:-2].rstrip() + "…"',
                         APP)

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
            self.assertIn(flashdrill.__version__, top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
