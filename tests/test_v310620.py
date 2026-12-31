"""v3.10.620: backup summary says the actual loss.

A hand-made backup with junk cards/stats/covers and no
dropped field summarised clean (dropped=0), then parse
reported entries left out.  The summary now counts the
loss in the backup itself, max with the recorded tally
so a parsed backup is not counted twice, phone+desktop.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
HAND = {
    "kind": "cardmark-backup", "backup_version": 1,
    "decks": [{"name": "d", "cards": [
        {"question": "q", "answer": "a"}, "junk"]}],
    "stats": {"k": {"due": "2027-01-01"}, "bad": "x"},
    "daily": {"2026-12-31": {"count": 5}},
    "settings": {"folders": [{"name": "F", "decks": ["nope"]}],
                 "deck_covers": {"nope": "red"}},
}


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class BackupSummaryLossTest(unittest.TestCase):
    def test_hand_backup_loss_is_said(self):
        summary = f.backup_summary(HAND)
        self.assertEqual(summary["cards"], 1)
        self.assertEqual(summary["dropped"], 3)
        parsed = f.parse_backup(HAND)
        self.assertEqual(sum(parsed["dropped"].values()), 3)

    def test_parsed_backup_not_counted_twice(self):
        parsed = f.parse_backup(HAND)
        self.assertEqual(f.backup_summary(parsed)["dropped"], 3)

    def test_clean_backup_stays_clean(self):
        clean = {"decks": [{"name": "d", "cards": [
            {"question": "q", "answer": "a"}]}],
            "stats": {}, "daily": {}, "settings": {}}
        self.assertEqual(f.backup_summary(clean)["dropped"], 0)

    def test_recorded_tally_still_said(self):
        pack = dict(HAND, dropped={"cards": 9})
        self.assertEqual(f.backup_summary(pack)["dropped"], 9)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.620 backup summary tests OK",
            result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.615 —", text)


if __name__ == "__main__":
    unittest.main()
