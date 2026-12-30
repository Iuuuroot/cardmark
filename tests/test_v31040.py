"""v3.10.74: FSRS optimizer (personal interval scale)."""
import datetime
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
HTML = (ROOT / "mobile" / "index.html").read_text(encoding="utf-8")


def records(grade, elapsed=30, stability=10.0, n=60):
    return {i: {"fsrs_log": [[elapsed, grade, stability]]}
            for i in range(n)}


class OptimizerTests(unittest.TestCase):
    def test_needs_50_samples(self):
        result = f.fsrs_optimize(records(3, n=49))
        self.assertFalse(result["adopted"])
        self.assertEqual(result["scale"], 1.0)
        self.assertEqual(result["samples"], 49)

    def test_remembering_longer_than_predicted_scales_up(self):
        result = f.fsrs_optimize(records(3))
        self.assertTrue(result["adopted"])
        self.assertGreater(result["scale"], 1.0)
        self.assertLess(result["log_loss"], result["baseline"])

    def test_forgetting_scales_down(self):
        result = f.fsrs_optimize(records(1))
        self.assertTrue(result["adopted"])
        self.assertLess(result["scale"], 1.0)

    def test_junk_log_entries_ignored(self):
        recs = records(3)
        recs["junk"] = {"fsrs_log": [["x"], None, [0, 9, -1]]}
        recs["junk2"] = {"fsrs_log": "nope"}
        self.assertEqual(f.fsrs_optimize(recs)["samples"], 60)

    def test_review_is_logged_and_scale_applies(self):
        rec = {"reps": 2, "interval": 4, "fsrs_stability": 4.0,
               "fsrs_difficulty": 5.0, "ease": 2.3,
               "last_reviewed": "2026-12-20"}
        f.fsrs_update(rec, 3, datetime.date(2026, 12, 29), 0.9)
        self.assertEqual(rec["fsrs_log"], [[9, 3, 4.0]])
        base = dict(rec)
        scaled = {"reps": 2, "interval": 4, "fsrs_stability": 4.0,
                  "fsrs_difficulty": 5.0, "ease": 2.3,
                  "last_reviewed": "2026-12-20"}
        f.fsrs_update(scaled, 3, datetime.date(2026, 12, 29),
                      0.9, scale=2.0)
        self.assertGreater(scaled["interval"], base["interval"])
        # Stored stability stays unscaled (no compounding).
        self.assertEqual(scaled["fsrs_stability"],
                         base["fsrs_stability"])

    def test_scale_clamped(self):
        self.assertEqual(f.clean_fsrs_scale(99), 2.0)
        self.assertEqual(f.clean_fsrs_scale(0), 0.5)
        self.assertEqual(f.clean_fsrs_scale("junk"), 1.0)

    def test_mobile_mirror_and_ui(self):
        self.assertIn("function fsrsOptimize", APP)
        self.assertIn('id="fsrs-optimize"', HTML)
        self.assertIn("fsrsScale", APP)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
