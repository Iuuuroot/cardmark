"""v3.9.6 regression: D pending-commit deferral (true fix),
B recovery entry + retry auto-dismiss, CJK punctuation /
halfwidth katakana, Animator omega 9.2/T measured settle,
popover row-level hover repaint, inactive selection colour,
style_selection dead code removed.
"""
import json
import math
import pathlib
import subprocess
import unittest

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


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


class V395Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")
        cls.css = read("mobile", "style.css")
        cls.html = read("mobile", "index.html")
        cls.py = read("flashdrill_app.py")

    # -- D: pending commit defers under a non-game overlay --
    def test_d_commit_waits_for_overlay_close(self):
        got = node(
            "(()=>{let now=0;const queue=[];"
            "const timers={setTimeout:(cb,ms)=>queue.push([now+ms,cb])};"
            "const run=(until)=>{queue.sort((a,b)=>a[0]-b[0]);"
            "while(queue.length&&queue[0][0]<=until){"
            "const [t,cb]=queue.shift();now=t;cb();"
            "queue.sort((a,b)=>a[0]-b[0]);}};"
            "let blocked=true,commits=0;"
            "m.afterFeedbackPause(950,()=>blocked,()=>commits++,timers);"
            "run(950);const duringOpen=commits;"
            "run(3000);const stillOpen=commits;"
            "blocked=false;run(4000);"
            "return {duringOpen,stillOpen,afterClose:commits}})()")
        self.assertEqual(got, {"duringOpen": 0, "stillOpen": 0,
                               "afterClose": 1})

    def test_d_mode_switch_during_deferral_cancels(self):
        # The caller's session guard runs at commit time: a
        # mode switch while deferred makes the commit stale.
        got = node(
            "(()=>{let now=0;const queue=[];"
            "const timers={setTimeout:(cb,ms)=>queue.push([now+ms,cb])};"
            "const run=(until)=>{queue.sort((a,b)=>a[0]-b[0]);"
            "while(queue.length&&queue[0][0]<=until){"
            "const [t,cb]=queue.shift();now=t;cb();"
            "queue.sort((a,b)=>a[0]-b[0]);}};"
            "let blocked=true,session=1,graded=0;"
            "const atAnswer=session;"
            "m.afterFeedbackPause(950,()=>blocked,()=>{"
            "if(atAnswer!==session)return;graded++;},timers);"
            "run(1200);session=2;blocked=false;run(3000);"
            "return graded})()")
        self.assertEqual(got, 0)

    def test_d_no_overlay_commits_after_pause(self):
        got = node(
            "(()=>{let now=0;const queue=[];"
            "const timers={setTimeout:(cb,ms)=>queue.push([now+ms,cb])};"
            "let commits=0;"
            "m.afterFeedbackPause(950,()=>false,()=>commits++,timers);"
            "const [t,cb]=queue.shift();"
            "const before=commits;cb();"
            "return {delay:t,before,after:commits}})()")
        self.assertEqual(got, {"delay": 950, "before": 0, "after": 1})

    def test_d_all_three_commits_defer(self):
        self.assertEqual(
            self.js.count("afterFeedbackPause(950, anySheetOpen"), 1)
        # v3.10.109: MC dwell is asymmetric 900/1200
        self.assertIn("mcFeedbackPauseMs(\n          ok, prefersReducedMotion())", self.js)
        self.assertEqual(
            self.js.count("afterFeedbackPause(700, anySheetOpen"), 1)
        # no bare feedback-pause timers left behind
        self.assertNotIn("}, 950);", self.js)

    # -- B: recovery entry + retry auto-dismiss --
    def test_b_recovery_entry_visibility(self):
        got = node("{zero:m.recoveryEntryVisible(0),"
                   "one:m.recoveryEntryVisible(1),"
                   "two:m.recoveryEntryVisible(2)}")
        self.assertEqual(got, {"zero": False, "one": True,
                               "two": True})
        self.assertIn('id="recovery-open"', self.html)
        self.assertIn('data-icon="recovery"', self.html)
        self.assertIn("syncRecoveryEntry();", self.js)
        self.assertIn('$("recovery-open").addEventListener', self.js)
        self.assertIn('recoveryOpen: "損壞資料救援"', self.js)
        self.assertIn('recoveryOpen: "Damaged-data recovery"',
                      self.js)

    def test_b_retry_success_dismisses_banner(self):
        retry = self.js.split("if (!corruptHeld.size) {", 1)[1]
        retry = retry.split("} else {", 1)[0]
        self.assertIn('recoveryKindShown === "corrupt-held"', retry)
        self.assertIn('$("recovery-banner").hidden = true', retry)
        self.assertIn('toast(t("recoveryResolved"))', retry)
        self.assertIn("syncRecoveryEntry();", retry)

    # -- CJK punctuation / halfwidth katakana --
    def test_cjk_punctuation_and_halfwidth_katakana(self):
        for text in ("。", "、", "・", "「答案」", "　", "ＡＢＣ",
                     "顯示答案", "ㄅㄆㄇ"):
            self.assertTrue(app.contains_cjk(text), repr(text))
        for text in ("ｱｲｳ", "ｶﾀｶﾅ", "ABC 123", ""):
            self.assertFalse(app.contains_cjk(text), repr(text))
        # mixed: real CJK still wins over halfwidth katakana
        self.assertTrue(app.contains_cjk("ｱ答"))

    # -- Animator omega 9.2/T, measured settle --
    def test_animator_omega_measured_settle(self):
        self.assertAlmostEqual(app.animator_omega(300), 11.0 / 0.3)
        self.assertAlmostEqual(app.animator_omega(80), 11.0 / 0.08)  # v3.10.5 short duration honoured
        for junk in (0, -5, float("nan"), float("inf"), None, "x"):
            value = app.animator_omega(junk)
            self.assertTrue(math.isfinite(value))
            self.assertLessEqual(value, 180.0)
        for duration in (160, 220, 300, 500):
            omega = app.animator_omega(duration)
            spring = app.Spring(0.0, 1.0, stiffness=omega * omega,
                                damping=2.0 * omega)
            elapsed = 0.0
            while elapsed < 5 and not spring.settled(0.001, 0.02):
                spring.step(0.001)
                elapsed += 0.001
            ratio = elapsed * 1000 / duration
            # v3.10.12 omega 11/T settles ~0.86x at 1ms steps
            self.assertGreaterEqual(ratio, 0.8, duration)
            self.assertLessEqual(ratio, 1.25, duration)

    # -- popover hover repaints two rows, not everything --
    def test_popover_hover_row_level_repaint(self):
        pop = object.__new__(app.RoundedPopover)
        pop._closed = False
        pop.hover = 0
        pop._scroll = 0
        pop._progress = 1.0
        pop.items = [(f"項目{i}", "checkmark", "", None)
                     for i in range(4)]
        pop._visible_rows = 4
        pop._row_h, pop._pad, pop._margin = 40.0, 6.0, 10
        pop._content_w = 260
        pop.separator_after = set()
        events = []

        class FakeCanvas:
            def delete(self, tag):
                events.append(("delete", tag))

        pop.canvas = FakeCanvas()
        pop._draw = lambda: events.append(("full",))
        pop._draw_row = lambda i, *a: events.append(("row", i))
        pop.set_hover(2)
        self.assertEqual(events, [("delete", "row-0"), ("row", 0),
                                  ("delete", "row-2"), ("row", 2)])
        # no-change motion still redraws nothing
        events.clear()
        pop.set_hover(2)
        self.assertEqual(events, [])
        # mid-entrance scale falls back to a full draw
        pop._progress = 0.5
        pop.set_hover(3)
        self.assertEqual(events, [("full",)])
        self.assertIn('tags=tag', self.py)
        self.assertIn("def _draw_row", self.py)

    # -- selection palette / dead code --
    def test_inactive_selection_and_no_dead_code(self):
        colors = app.inactive_selection_colors()
        self.assertEqual(colors["inactiveselectbackground"],
                         colors["selectbackground"])
        # Entry/Listbox reject inactiveselectbackground: the
        # base palette must stay Entry-safe.
        self.assertNotIn("inactiveselectbackground",
                         app.selection_colors())
        self.assertFalse(hasattr(app, "style_selection"))
        self.assertNotIn("def style_selection", self.py)

    def test_rules_kept(self):
        self.assertIn("html,body{overflow-x:clip}", self.css)
        self.assertIn("--icon-chip:36px", self.css)
        self.assertIn("--bg:#ffffff", self.css)
        self.assertIn("jf open huninn", self.css)
        self.assertIn("MIT", read("LICENSE"))

    def test_version_and_changelog(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', self.js)
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        head = read("CHANGELOG.md").split("## [3.9.4]")[0]
        self.assertIn("## [3.9.6]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)


if __name__ == "__main__":
    unittest.main()
