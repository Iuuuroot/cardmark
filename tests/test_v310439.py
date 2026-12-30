"""v3.10.439: data safety (plain words).

Desktop backup export shared the restore safety caps, so a
20,000-card deck exported "successfully" with only the first
10,000 cards (200 decks max) — silent loss in the very file
meant to prevent it.  Export is now complete; restoring an
untrusted backup stays capped and reports the dropped count.
On the phone, partly damaged data whose original could not
be quarantined (quota) was overwritten by the next save, and
the cross-tab path never quarantined at all while claiming
it had; both now hold the original and pause saves.  Core
save_stats(daily=None) likewise overwrote a corrupt stats
file when preserving it first had failed.
"""
import pathlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310439DataSafety(unittest.TestCase):
    def test_backup_export_is_complete(self):
        decks = [{"name": "deck %d" % i, "id": "id-%d" % i,
                  "cards": [{"q": "q", "a": "a"}]}
                 for i in range(201)]
        backup = f.make_backup({}, decks=decks)
        self.assertEqual(len(backup["decks"]), 201)
        big = [{"name": "n" * 250, "id": "x" * 600,
                "cards": [{"q": "q%d" % i, "a": "a",
                           "tags": ["t%d" % j for j in range(40)],
                           "hint": "h" * 100_001}
                          for i in range(10_001)]}]
        backup = f.make_backup({}, decks=big)
        deck = backup["decks"][0]
        self.assertEqual(len(deck["cards"]), 10_001)
        self.assertEqual(len(deck["name"]), 250)
        self.assertEqual(len(deck["id"]), 600)
        self.assertEqual(len(deck["cards"][0]["tags"]), 40)
        self.assertEqual(len(deck["cards"][0]["hint"]), 100_001)

    def test_restore_stays_capped_and_reports_dropped(self):
        big = [{"name": "big",
                "cards": [{"q": "q%d" % i, "a": "a"}
                          for i in range(10_001)]}]
        backup = f.make_backup({}, decks=big)
        parsed = f.parse_backup(backup)
        self.assertEqual(len(parsed["decks"][0]["cards"]),
                         f.IMPORT_MAX_CARDS)
        self.assertGreaterEqual(
            f.backup_summary(parsed)["dropped"], 1)

    def test_save_stats_daily_none_keeps_corrupt_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_text("{corrupt!!", encoding="utf-8")
            with mock.patch.object(
                    f, "_backup_corrupt_stats",
                    return_value=False):
                with self.assertRaises(OSError):
                    f.save_stats({"a": {"right": 1}}, path)
            self.assertEqual(path.read_text(encoding="utf-8"),
                             "{corrupt!!")
            # Daily still preserved on the healthy path.
            f.save_stats(
                {"a": {"right": 1}}, path,
                daily={"2026-12-31": {"reviewed": 2,
                                      "correct": 1}})
            f.save_stats({"a": {"right": 2}}, path)
            self.assertEqual(
                f.load_daily(path)["2026-12-31"]["reviewed"], 2)

    def test_mobile_partial_quarantine_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function attemptPartialQuarantine", js)
        self.assertIn('attemptQuarantine(store, storageKey, raw, '
                      '".partial")', js)
        # Boot: failed quarantine holds + pauses saves.
        self.assertIn("attemptPartialQuarantine(\n"
                      "            localStorage, storageKey, raw)",
                      js)
        # Cross-tab: quarantine before the toast claims it.
        self.assertIn("attemptPartialQuarantine(\n"
                      "        localStorage, KEY, e.newValue)",
                      js)
        self.assertIn('showRecoveryNotice("corrupt-held")', js)
        # The old swallow-and-overwrite path is gone.
        self.assertNotIn('storageKey + ".partial"', js)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
