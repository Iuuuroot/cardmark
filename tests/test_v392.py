"""v3.9.3 desktop round 3 regression."""
import json
import flashdrill as _fd
_V = _fd.__version__
import pathlib
import subprocess
import unittest

import flashdrill
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class FakeRoot:
    def __init__(self):
        self.pending = {}
        self._id = 0

    def after(self, _ms, cb):
        self._id += 1
        self.pending[self._id] = cb
        return self._id

    def after_cancel(self, ident):
        self.pending.pop(ident, None)


class V392Tests(unittest.TestCase):
    def test_bopomofo_and_fullwidth_are_cjk(self):
        for text in ("ㄅㄆㄇ", "ㄪ", "ＡＢＣ", "１２３", "，。", "𠀀"):
            self.assertTrue(app.contains_cjk(text), text)
        self.assertFalse(app.contains_cjk("ABC 123"))
        self.assertEqual(
            app.text_font_family("ㄅ", "Inter", "Huninn"), "Huninn")

    def test_animator_interrupt_honours_duration(self):
        now = [0.0]
        root = FakeRoot()
        animator = app.Animator(root, clock=lambda: now[0])

        def pump(seconds):
            end = now[0] + seconds
            while now[0] < end:
                now[0] = min(end, now[0] + 1 / 120)
                cbs = list(root.pending.values())
                root.pending.clear()
                for cb in cbs:
                    cb()

        seen, done = [], []
        animator.animate("k", 0.0, 100.0, 1000, app.IOS_EASE,
                         seen.append, on_done=lambda: done.append(1))
        pump(0.1)
        # Short interrupt must settle near its 80ms duration,
        # not drag on a fixed spring.
        animator.animate("k", 0.0, 0.0, 80, app.IOS_EASE,
                         seen.append, on_done=lambda: done.append(2))
        pump(0.16)
        self.assertLess(abs(seen[-1]), 1.0)
        pump(0.5)
        self.assertEqual(seen[-1], 0.0)
        self.assertEqual(done, [1, 2])

    def test_chip_dpi_and_popover_guard_and_selection(self):
        self.assertIn("chip = 34.0 * UI_SCALE", SRC)
        self.assertIn("10 * UI_SCALE", SRC)
        self.assertIn("if self._closed or index == self.hover:", SRC)
        # v3.9.6: Text/Listbox sites use the inactive-aware
        # palette; Entry keeps the base one.
        self.assertGreaterEqual(
            SRC.count("**selection_colors()")
            + SRC.count("**inactive_selection_colors()"), 8)
        self.assertNotIn('selectbackground=COLORS["badge"]', SRC)
        colors = app.selection_colors()
        self.assertEqual(colors["selectbackground"],
                         app.COLORS["badge"])
        self.assertEqual(colors["selectforeground"], app.COLORS["fg"])

    def test_sheet_hittest_and_corrupt_collection(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn(".closing *{pointer-events:none!important}", css)
        self.assertIn("const corruptHeld = new Map()", js)
        self.assertIn("corruptHeld.set(attempt.held.key", js)
        self.assertNotIn("let corruptHeld = null", js)

    def test_parse_backup_cleans(self):
        out = subprocess.run(
            ["node", "-e", """
const m=require("./mobile/app.js");
const b=m.parseBackup({kind:"cardmark-backup",backup_version:1,
 stats:{a:{right:"x"},b:"junk"},
 daily:{"2026-01-01":{reviewed:2,correct:9}},
 settings:{language:"xx",theme:"x",sprint_best:-1},
 exported_at:123,app_version:{},
 decks:[{name:"d",cards:[{q:"q",a:"a"}]}]});
console.log(JSON.stringify(b));"""],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        b = json.loads(out.stdout)
        self.assertEqual(b["daily"]["2026-01-01"]["correct"], 2)
        # v3.10.17: junk language dropped, not coerced over local
        self.assertNotIn("language", b["settings"])
        self.assertNotIn("sprint_best", b["settings"])
        self.assertEqual(b["exported_at"], "")
        self.assertNotIn("b", b["stats"])

    def test_version(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'app_version: "{_V}"',
                      (ROOT / "mobile/app.js").read_text(
                          encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
