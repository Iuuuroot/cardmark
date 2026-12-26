"""v3.7.3 locks: atomic CLI stats, session resume, 20k perf."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import flashdrill
import flashdrill_app
from flashdrill import Card


class AtomicStatsTests(unittest.TestCase):
    def test_save_stats_round_trip_and_daily_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "stats.json"
            flashdrill.save_stats({}, p, daily={"2026-12-27": {"reviewed": 3}})
            flashdrill.save_stats({}, p)  # daily=None preserves
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(data["daily"]["2026-12-27"]["reviewed"], 3)
            self.assertEqual(list(Path(td).glob("*.tmp")), [])

    def test_failed_replace_keeps_original_no_tmp(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "stats.json"
            p.write_text('{"version": 3, "cards": {}, "daily": {}}',
                         encoding="utf-8")
            before = p.read_text(encoding="utf-8")
            with mock.patch.object(flashdrill.os, "replace",
                                   side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    flashdrill.save_stats({}, p, daily={})
            self.assertEqual(p.read_text(encoding="utf-8"), before)
            self.assertEqual(list(Path(td).glob("*.tmp")), [])

    def test_missing_parent_still_raises(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "nope" / "stats.json"
            with self.assertRaises(FileNotFoundError):
                flashdrill.save_stats({}, p, daily={})


class SessionResumeTests(unittest.TestCase):
    def _session(self):
        cards = [Card(f"q{i}", f"a{i}") for i in range(5)]
        s = flashdrill_app.SessionController(cards, {})
        s.index = 2
        s.reviewed = 2
        s.correct = 1
        return cards, s

    def test_round_trip_unrevealed(self):
        cards, s = self._session()
        resume = flashdrill_app.make_session_resume(
            s, ["deck.md"], "all", None, False, now=1_000_000)
        self.assertIsNotNone(resume)
        self.assertNotIn("revealed", resume)
        restored = flashdrill_app.restore_session_resume(
            resume, cards, ["deck.md"], {}, now=1_000_100)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.index, 2)
        self.assertEqual(restored.reviewed, 2)
        self.assertFalse(restored.revealed)
        self.assertFalse(restored.hint_shown)

    def test_discard_cases(self):
        cards, s = self._session()
        resume = flashdrill_app.make_session_resume(
            s, ["deck.md"], "all", None, False, now=1_000_000)
        # expired
        self.assertIsNone(flashdrill_app.restore_session_resume(
            resume, cards, ["deck.md"], {}, now=1_000_000 + 8 * 86400))
        # deck files differ
        self.assertIsNone(flashdrill_app.restore_session_resume(
            resume, cards, ["other.md"], {}, now=1_000_100))
        # a queued card vanished
        self.assertIsNone(flashdrill_app.restore_session_resume(
            resume, cards[:4], ["deck.md"], {}, now=1_000_100))
        # corrupt shapes
        for junk in (None, "x", [], {"v": 99}, dict(resume, index="x"),
                     dict(resume, card_ids=[]),
                     dict(resume, saved_at="soon")):
            self.assertIsNone(
                flashdrill_app.clean_session_resume(junk, now=1_000_100),
                junk)

    def test_finished_or_none_not_saved(self):
        cards, s = self._session()
        s.index = len(cards)  # finished
        self.assertIsNone(flashdrill_app.make_session_resume(
            s, ["deck.md"], "all", None, False))
        self.assertIsNone(flashdrill_app.make_session_resume(
            None, ["deck.md"], "all", None, False))

    def test_clean_settings_drops_junk_resume_keeps_good(self):
        cards, s = self._session()
        resume = flashdrill_app.make_session_resume(
            s, ["deck.md"], "all", None, False)
        good = flashdrill_app.clean_settings({"session_resume": resume})
        self.assertIn("session_resume", good)
        bad = flashdrill_app.clean_settings(
            {"session_resume": {"v": 1, "junk": True}})
        self.assertNotIn("session_resume", bad)


class LargeDeckPerfTests(unittest.TestCase):
    def test_20k_paths_not_quadratic(self):
        cards = [Card(f"question {i} about topic {i % 50}",
                      f"answer {i}", tags=[f"t{i % 10}"])
                 for i in range(20000)]
        stats = {}
        t0 = time.perf_counter()
        q = flashdrill.typed_queue(cards, stats, limit=20)
        typed_s = time.perf_counter() - t0
        self.assertEqual(len(q), 20)
        self.assertLess(typed_s, 1.0)
        # warm-cache kind counts must stay well under the old 3.9s
        flashdrill.test_kind_counts(cards)
        t0 = time.perf_counter()
        counts = flashdrill.test_kind_counts(cards)
        self.assertLess(time.perf_counter() - t0, 1.0)
        self.assertTrue(all(v > 0 for v in counts.values()))


if __name__ == "__main__":
    unittest.main()
