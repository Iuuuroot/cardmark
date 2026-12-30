"""v3.9.6 regression: D scenarios 3/4 dedicated tests
(stacked overlays, Esc/backdrop dismissal), Animator omega
OverflowError guard, release-notes sync assertion."""
import json
import math
import pathlib
import re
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


TIMERS = (
    "let now=0;const queue=[];"
    "const timers={setTimeout:(cb,ms)=>queue.push([now+ms,cb])};"
    "const run=(until)=>{queue.sort((a,b)=>a[0]-b[0]);"
    "while(queue.length&&queue[0][0]<=until){"
    "const [t,cb]=queue.shift();now=t;cb();"
    "queue.sort((a,b)=>a[0]-b[0]);}};")


class V396Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")
        cls.css = read("mobile", "style.css")

    # -- D scenario 3: two overlays, close only one --
    def test_d_two_overlays_close_one_still_defers(self):
        got = node(
            "(()=>{" + TIMERS +
            "const sheets=[{hidden:false,closing:false},"
            "{hidden:false,closing:false}];"
            "let commits=0;"
            "m.afterFeedbackPause(950,"
            "()=>m.anySheetOpenFrom(sheets),()=>commits++,timers);"
            "run(950);const bothOpen=commits;"
            # Esc/backdrop closes only the topmost sheet
            "sheets[1].closing=true;sheets[1].hidden=true;"
            "run(3000);const oneLeft=commits;"
            "sheets[0].closing=true;sheets[0].hidden=true;"
            "run(4000);"
            "return {bothOpen,oneLeft,afterBoth:commits}})()")
        self.assertEqual(got, {"bothOpen": 0, "oneLeft": 0,
                               "afterBoth": 1})

    # -- D scenario 4a: Esc dismissal unblocks exactly once --
    def test_d_esc_dismissal_commits_once(self):
        got = node(
            "(()=>{" + TIMERS +
            "const sheet={hidden:false,closing:false};"
            "let commits=0;"
            "m.afterFeedbackPause(950,"
            "()=>m.anySheetOpenFrom([sheet]),()=>commits++,timers);"
            "run(1200);const beforeEsc=commits;"
            # Esc: hideSheet marks closing, then hidden
            "sheet.closing=true;run(2000);"
            "sheet.hidden=true;sheet.closing=false;run(5000);"
            "return {beforeEsc,afterEsc:commits}})()")
        self.assertEqual(got, {"beforeEsc": 0, "afterEsc": 1})
        # Esc dispatch skips hidden/closing sheets (topmost first)
        self.assertIn('!$(id).classList.contains("closing")',
                      self.js)

    # -- D scenario 4b: backdrop dismissal unblocks once --
    def test_d_backdrop_dismissal_commits_once(self):
        got = node(
            "(()=>{" + TIMERS +
            "const sheet={hidden:false,closing:false};"
            "let commits=0;"
            "m.afterFeedbackPause(700,"
            "()=>m.anySheetOpenFrom([sheet]),()=>commits++,timers);"
            "run(1500);const beforeTap=commits;"
            # backdrop tap closes the sheet
            "sheet.closing=true;sheet.hidden=true;run(4000);"
            "return {beforeTap,afterTap:commits}})()")
        self.assertEqual(got, {"beforeTap": 0, "afterTap": 1})
        # backdrop handlers close only on the shell itself
        self.assertIn('e.target === $("shortcuts-sheet")',
                      self.js)

    def test_any_sheet_open_from_states(self):
        got = node(
            "{none:m.anySheetOpenFrom([]),"
            "hidden:m.anySheetOpenFrom([{hidden:true}]),"
            "closing:m.anySheetOpenFrom("
            "[{hidden:false,closing:true}]),"
            "open:m.anySheetOpenFrom([{hidden:false}]),"
            "mixed:m.anySheetOpenFrom([{hidden:true},"
            "{hidden:false,closing:true},{hidden:false}]),"
            "junk:m.anySheetOpenFrom(null)}")
        self.assertEqual(got, {"none": False, "hidden": False,
                               "closing": False, "open": True,
                               "mixed": True, "junk": False})
        # DOM anySheetOpen routes through the pure decision
        self.assertIn("return anySheetOpenFrom(", self.js)

    # -- Animator omega OverflowError --
    def test_animator_omega_huge_int_no_overflow(self):
        for junk in (10 ** 400, -(10 ** 400), 10 ** 308,
                     float("inf"), float("nan"), None, "x", object()):
            value = app.animator_omega(junk)
            self.assertTrue(math.isfinite(value), repr(junk))
            self.assertGreater(value, 0)
            self.assertLessEqual(value, 60.0)
        # sane durations unchanged
        self.assertAlmostEqual(app.animator_omega(300), 11.0 / 0.3)
        self.assertAlmostEqual(app.animator_omega(80), 11.0 / 0.08)

    # -- release notes cannot stall behind the version --
    def test_release_notes_in_sync_both_workflows(self):
        version = flashdrill.__version__
        for name in ("build-exe.yml", "build-apk.yml"):
            body = read(".github", "workflows", name)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertTrue(notes, name)
            self.assertEqual(notes[0], version,
                             f"{name} release notes stalled")
            line = next(ln for ln in body.splitlines()
                        if f"- **v{version} —" in ln)
            self.assertIn("牌組封面＋今日推薦", line)
            # bilingual: CJK present in the same line
            self.assertTrue(app.contains_cjk(line), name)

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
        head = read("CHANGELOG.md").split("## [3.9.5]")[0]
        self.assertIn("## [3.9.6]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)


if __name__ == "__main__":
    unittest.main()
