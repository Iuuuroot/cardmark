"""v3.10.35: FSRS-4.5 scheduler alongside SM-2."""
import copy
import unittest
from datetime import date, timedelta

import flashdrill as f

DAY = date(2026, 1, 1)


def mature(**kw):
    rec = {"right": 8, "wrong": 1, "reps": 5, "interval": 30,
           "ease": 2.5, "due": "2026-01-31",
           "last_reviewed": "2026-01-01",
           "recent_results": [1, 1, 1]}
    rec.update(kw)
    return rec


class FsrsFormulaTests(unittest.TestCase):
    def test_new_card_intervals_monotonic_by_grade(self):
        intervals = [f.fsrs_update({}, g, DAY)["interval"]
                     for g in (1, 2, 3, 4)]
        self.assertEqual(intervals, sorted(intervals))
        self.assertLess(intervals[0], intervals[3])

    def test_again_shortens_easy_lengthens(self):
        again = f.fsrs_update(mature(), 1, date(2026, 1, 31))
        hard = f.fsrs_update(mature(), 2, date(2026, 1, 31))
        good = f.fsrs_update(mature(), 3, date(2026, 1, 31))
        easy = f.fsrs_update(mature(), 4, date(2026, 1, 31))
        self.assertEqual(again["interval"], 1)
        self.assertLess(again["fsrs_stability"], 30)
        self.assertLess(hard["interval"], good["interval"])
        self.assertLess(good["interval"], easy["interval"])
        self.assertGreater(good["interval"], 30)

    def test_higher_retention_shorter_interval(self):
        self.assertGreater(f.fsrs_interval(30, 0.80),
                           f.fsrs_interval(30, 0.90))
        self.assertGreater(f.fsrs_interval(30, 0.90),
                           f.fsrs_interval(30, 0.97))
        self.assertEqual(f.fsrs_interval(30, 0.90), 30)

    def test_retrievability_decays(self):
        self.assertEqual(f.fsrs_retrievability(0, 30), 1.0)
        self.assertAlmostEqual(f.fsrs_retrievability(30, 30), 0.9,
                               places=6)
        self.assertLess(f.fsrs_retrievability(60, 30), 0.9)

    def test_retention_and_algorithm_cleaning(self):
        self.assertEqual(f.clean_retention(90), 0.9)
        self.assertEqual(f.clean_retention(0.5), 0.8)
        self.assertEqual(f.clean_retention(0.999), 0.97)
        self.assertEqual(f.clean_retention("junk"), 0.9)
        self.assertEqual(f.clean_scheduler_algorithm("FSRS"), "fsrs")
        self.assertEqual(f.clean_scheduler_algorithm("junk"), "sm2")
        self.assertEqual(f.clean_scheduler_algorithm(None), "sm2")

    def test_bounds_clamped(self):
        rec = mature(fsrs_stability=999999, fsrs_difficulty=99)
        out = f.fsrs_update(rec, 4, date(2026, 1, 31))
        self.assertLessEqual(out["interval"], 36500)
        self.assertLessEqual(out["fsrs_stability"], 36500)
        self.assertLessEqual(out["fsrs_difficulty"], 10)
        self.assertGreaterEqual(out["fsrs_difficulty"], 1)
        junk = f.fsrs_update(
            {"fsrs_stability": "x", "fsrs_difficulty": None}, 3, DAY)
        self.assertGreater(junk["interval"], 0)

    def test_junk_grade_raises_untouched(self):
        rec = mature()
        before = copy.deepcopy(rec)
        with self.assertRaises(ValueError):
            f.fsrs_update(rec, 99, DAY)
        self.assertEqual(rec, before)


class FsrsMigrationTests(unittest.TestCase):
    def test_legacy_record_seeds_from_interval_and_ease(self):
        out = f.fsrs_update(mature(), 3, date(2026, 1, 31))
        self.assertIn("fsrs_stability", out)
        self.assertIn("fsrs_difficulty", out)
        # Progress preserved, not reset.
        self.assertEqual(out["right"], 9)
        self.assertEqual(out["reps"], 6)
        self.assertGreater(out["interval"], 30)

    def test_switching_back_and_forth_keeps_progress(self):
        rec = mature()
        rec = f.schedule_update(rec, 3, date(2026, 1, 31),
                                algorithm="fsrs")
        interval_after_fsrs = rec["interval"]
        rec = f.schedule_update(
            rec, 3, date(2026, 1, 31) + timedelta(
                days=interval_after_fsrs), algorithm="sm2")
        self.assertGreater(rec["interval"], 0)
        self.assertEqual(rec["right"], 10)
        rec = f.schedule_update(
            rec, 4, date(2026, 1, 31) + timedelta(
                days=interval_after_fsrs + rec["interval"]),
            algorithm="fsrs")
        self.assertGreater(rec["interval"], 0)
        self.assertIn("fsrs_stability", rec)
        self.assertEqual(rec["right"], 11)

    def test_default_algorithm_is_sm2_unchanged(self):
        a = f.schedule_update(mature(), 3, date(2026, 1, 31))
        b = f.sm2_update(mature(), 3, date(2026, 1, 31))
        self.assertEqual(a, b)
        self.assertNotIn("fsrs_stability", a)

    def test_same_day_repeat_freezes_schedule(self):
        rec = f.fsrs_update({}, 3, DAY)
        interval = rec["interval"]
        rec = f.fsrs_update(rec, 4, DAY)
        self.assertEqual(rec["interval"], interval)
        self.assertEqual(rec["right"], 2)

    def test_ease_mirror_keeps_leech_signal(self):
        rec = mature(fsrs_stability=2.0, fsrs_difficulty=9.5)
        out = f.fsrs_update(rec, 2, date(2026, 1, 31))
        self.assertLessEqual(out["ease"], 1.6)


if __name__ == "__main__":
    unittest.main()
