"""v3.10.474: accessibility re-checked.

Match results were colour + shake + a status line screen
readers never hear (its 100ms timer keeps it aria-live=
"off"), so a screen-reader player heard neither matched
nor wrong.  The timed exam only turned its countdown red /
warning-coloured: a screen-reader user heard nothing until
the exam handed itself in, and desktop had no warning
words at all.  Matched/wrong and the urgency crossings
(last minute, last 10 seconds) announce once now, and
matched/wrong tiles and MC options carry a check/cross
glyph so the fact is not red-vs-green alone.
"""
import pathlib
import shutil
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
APP_PY = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class ExamWarningWords(unittest.TestCase):
    def test_desktop_warning_key(self):
        key = app.exam_time_warning_key
        self.assertIsNone(key(600))
        self.assertIsNone(key(61))
        self.assertEqual(key(60), "exam_warning")
        self.assertEqual(key(11), "exam_warning")
        self.assertEqual(key(10), "exam_critical")
        self.assertEqual(key(1), "exam_critical")
        # At/after zero the exam hands itself in; no warning.
        self.assertIsNone(key(0))
        self.assertIsNone(key(-5))

    def test_desktop_strings_and_tick_wiring(self):
        for text in ('"exam_warning": "剩不到 1 分鐘"',
                     '"exam_critical": "最後 10 秒"',
                     '"exam_warning": "Under a minute left"',
                     '"exam_critical": "Last 10 seconds"'):
            self.assertIn(text, APP_PY)
        self.assertIn("exam_time_warning_key(remaining_exact)", APP_PY)
        self.assertIn('text += " · ⚠ " + self._t(warning_key)',
                      APP_PY)


class MobileAnnouncements(unittest.TestCase):
    def test_pure_helpers_via_node(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        script = (
            "const m = require(process.argv[1]);"
            "const out = ["
            "m.examUrgencyAnnouncement(null, 'warning'),"
            "m.examUrgencyAnnouncement('calm', 'warning'),"
            "m.examUrgencyAnnouncement('warning', 'warning'),"
            "m.examUrgencyAnnouncement('warning', 'critical'),"
            "m.examUrgencyAnnouncement('calm', 'critical'),"
            "m.examUrgencyAnnouncement('critical', 'warning'),"
            "m.matchAnnounceKind('matched', false),"
            "m.matchAnnounceKind('wrong', false),"
            "m.matchAnnounceKind('matched', true),"
            "m.matchAnnounceKind('selected', false)];"
            "process.stdout.write(JSON.stringify(out));")
        proc = subprocess.run(
            [node, "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            proc.stdout,
            '[null,"warning",null,"critical","critical",null,'
            '"matched","wrong",null,null]')

    def test_announce_wiring_and_strings(self):
        # Exam crossing announces once; timer stays silent.
        self.assertIn("examUrgencyAnnouncement(\n"
                      "      lastExamUrgency, progress.urgency)", JS)
        self.assertIn('"examAnnounceCritical" : "examAnnounceWarning"',
                      JS)
        for text in ('examAnnounceWarning: "考試剩不到 1 分鐘"',
                     'examAnnounceCritical: "考試最後 10 秒"',
                     'examAnnounceWarning: "Exam: under a minute left"',
                     'examAnnounceCritical: "Exam: last 10 seconds"'):
            self.assertIn(text, JS)
        html = (ROOT / "mobile/index.html").read_text(
            encoding="utf-8")
        self.assertIn('id="exam-bar-text" role="timer" '
                      'aria-live="off"', html)
        self.assertIn('id="match-status" class="match-status" '
                      'aria-live="off"', html)
        # Match results announce with counts.
        self.assertIn("matchAnnounceKind(\n      event.result, "
                      "event.done)", JS)
        for text in ('matchAnnounceMatched: "配對成功，已配對 {m}/{n}"',
                     'matchAnnounceWrong: "配錯了，目前配錯 {x} 次"',
                     'matchAnnounceMatched: "Matched — {m} of {n} pairs"',
                     'matchAnnounceWrong: "Not a pair. '
                     'Mistakes so far: {x}"'):
            self.assertIn(text, JS)


class NotColourAlone(unittest.TestCase):
    def test_mobile_glyphs(self):
        self.assertIn('.match-tile.matched::after{content:"✓"}',
                      CSS)
        self.assertIn('.match-tile.wrong::after{content:"✗"}', CSS)
        self.assertIn('.mc-option.right::after{content:"✓"}', CSS)
        self.assertIn('.mc-option.wrong::after{content:"✗"}', CSS)

    def test_desktop_match_glyphs(self):
        for text in ('mark(tile["tile_id"], "●")',
                     'mark(tile_id, "✓")',
                     'mark(tile_id, "✗")',
                     'b.configure(text=tile["text"])'):
            self.assertIn(text, APP_PY)


class VersionConsistent(unittest.TestCase):
    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
