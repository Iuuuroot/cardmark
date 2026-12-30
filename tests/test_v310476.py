"""v3.10.476: saving re-checked, steady grading lands.

Desktop debounced saves re-armed their 500ms timer on every
grade, so grading steadily faster than twice a second
postponed the write indefinitely (the phone scheduler's
first deadline already won); a crash in a long burst lost
the whole burst.  The first schedule now arms the timer and
later grades only mark dirty, for stats and for the session
-resume settings write alike.  A failed synchronous flush
also stays pending now: _stats_pending was only set by the
deferred saver, so a reload after a failed direct save
re-read the stale file over the unsaved progress.
"""
import json
import pathlib
import tempfile
import unittest
from unittest import mock

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


def _body(name, next_name):
    start = APP.index(f"    def {name}")
    end = APP.index(f"    def {next_name}", start)
    return APP[start:end]


class FirstDeadlineWins(unittest.TestCase):
    def test_stats_schedule_never_rearms(self):
        body = _body("_schedule_stats_save", "_warn_save_failed")
        self.assertIn("if self._stats_save_after is not None:\n"
                      "            return", body)
        self.assertNotIn("after_cancel", body)

    def test_settings_schedule_never_rearms(self):
        body = _body("_schedule_settings_save",
                     "_flush_settings_save")
        self.assertIn("if self._settings_save_after is not None:\n"
                      "            return", body)
        self.assertNotIn("after_cancel", body)

    def test_flush_still_clears_the_timer(self):
        # First-deadline is only sound if every flush/clear
        # path drops the armed id, so the next schedule can
        # arm a fresh timer instead of returning forever.
        for name, nxt, attr in (
                ("_flush_stats_save", "_schedule_settings_save",
                 "_stats_save_after"),
                ("_flush_settings_save", "_flush_pending_saves",
                 "_settings_save_after")):
            body = _body(name, nxt)
            self.assertIn(f"self.{attr} = None", body, name)


class FailedFlushStaysPending(unittest.TestCase):
    def test_direct_save_failure_survives_reload(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            deck = root / "a.md"
            deck.write_text("# A\n\nQ: q\nA: a\n",
                            encoding="utf-8")
            state = app.AppState(stats_file=root / "stats.json")
            state.load_paths([deck])
            cid = state.cards[0].id
            state.stats[cid] = {"right": 3, "wrong": 1}
            state.daily["2026-12-31"] = {
                "reviewed": 4, "correct": 3}
            # Synchronous path (no deferred saver): the write
            # fails, and the failure must stay pending.
            with mock.patch.object(
                    f, "save_stats",
                    side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    state.save_stats()
                self.assertTrue(state._stats_pending)
                # A reload inside the failure (edit/delete/
                # import all reload) must keep the unsaved
                # progress, not re-read the stale file.
                state.load_paths([deck])
            self.assertEqual(state.stats[cid]["right"], 3)
            self.assertEqual(
                state.daily["2026-12-31"]["reviewed"], 4)
            # Space freed: the retry lands and clears pending.
            state.flush_stats()
            self.assertFalse(state._stats_pending)
            on_disk = json.loads(
                (root / "stats.json").read_text("utf-8"))
            self.assertEqual(on_disk["cards"][cid]["right"], 3)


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
