"""v3.10.495: cross-tab sync re-checked, both tabs' grades
count and open sheets stay current.

Grading in two tabs inside the save-coalescing window lost
counts: the day's reviewed/correct and a card's right/wrong
kept only the larger side, and an undo in the other tab was
resurrected by any unrelated pending write here.  Counts
merge by delta against the last saved state now.  Open
surfaces also stayed stale until closed (render defers
under a sheet): mode counts/active chip, stats, the haptics
switch, share summary and exam hint refresh on sync.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310495CrossTab(unittest.TestCase):
    def test_delta_merge_wiring(self):
        js = read("mobile", "app.js")
        merge = js.split("function mergePendingProgress")[1]
        merge = merge.split("function recoveryEntryVisible")[0]
        # Untouched local record adopts the remote version
        # whole (undo reductions included).
        self.assertIn("if (baseRec0 && sameJson(rec, baseRec0))",
                      merge)
        # Both-changed counts merge by delta, reading the
        # healed snapshot (not a pre-loop-adopted local).
        self.assertIn("const healedStats = { ...stats };", merge)
        self.assertIn("safeNum(healedStats[id][field])", merge)
        self.assertIn("const healedDaily = { ...daily };", merge)
        self.assertIn("mergeDailyDelta(day, entry)", merge)
        self.assertIn("mergeDailyDelta(day, null)", merge)

    def test_open_surfaces_refresh_on_sync(self):
        js = read("mobile", "app.js")
        sync = js.split('window.addEventListener("storage"')[1]
        for call in ('if (!$("mode-sheet").hidden) '
                     'refreshModeSheet();',
                     'if (!$("stats-page").hidden) renderStats();',
                     "refreshHapticsRow();",
                     'if (!$("share-sheet").hidden) '
                     'refreshShareSheet();',
                     'if (!$("exam-sheet").hidden) '
                     'refreshExamHint();'):
            self.assertIn(call, sync)
        # Active scope chip follows state in refreshModeSheet.
        mode = js.split("function refreshModeSheet")[1]
        mode = mode.split("function start(")[0]
        self.assertIn('chip.classList.toggle("on", on)', mode)
        # Exam hint recomputes buildable count after sync
        # cleared the cache instead of overstating it.
        hint = js.split("function refreshExamHint()")[1]
        hint = hint.split('$("exam-count")')[0]
        self.assertIn("examAvailableCount(", hint)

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
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
