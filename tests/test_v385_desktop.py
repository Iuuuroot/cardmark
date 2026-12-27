"""v3.8.5 desktop speed & scale (20,000 cards).

Locked here: the stats file is JSON-parsed once at startup
(init daily + first load share the payload, corrupt files still
back up and heal, legacy v1 still migrates), the debounced save
writes compact JSON, tag/statistics/Statistics-page aggregates
are cached per data revision, undo snapshots carry one card
record + one daily entry instead of deep-copying the whole
stats dict, squircle corners use precomputed unit offsets with
radius-adaptive steps, canvas controls/dashboard/stats page
skip identical repaints (theme flips still repaint), cold
dashboard repaints coalesce longer on large decks, and —
the real bug — wheel/scrollbar scrolling extends the
search/browser row chunk instead of hitting a wall at row 300.
Only the Show-answer button reveals.

Headless logic tests always run; GUI tests run under Xvfb/a
real display and skip cleanly without one.  Timing thresholds
are deliberately loose (shared CI CPUs); call counts and row
counts carry the precise assertions.
"""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import flashdrill
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


def write_deck(path, count, tags=True):
    lines = []
    for i in range(count):
        lines.append(f"## Q{i} word{i}\nA{i} definition {i}\n")
        if tags:
            lines.append(f"Tags: tag{i % 10}\n")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


class PureScaleHelperTests(unittest.TestCase):
    def test_chunk_extend_target(self):
        target = app.chunk_extend_target
        # Near the bottom of the rendered chunk, more waiting.
        self.assertEqual(target(1.0, 300, 20000), 599)
        self.assertEqual(target(0.85, 300, 20000), 599)
        # Not near the bottom yet: no extension.
        self.assertIsNone(target(0.5, 300, 20000))
        self.assertIsNone(target(0.84, 300, 20000))
        # Everything already rendered / nothing rendered.
        self.assertIsNone(target(1.0, 20000, 20000))
        self.assertIsNone(target(1.0, 0, 20000))
        # Final chunk clamps to the result count.
        self.assertEqual(target(1.0, 19950, 20000), 19999)
        self.assertIsNone(target("junk", 300, 20000))
        self.assertIsNone(target(None, 300, 20000))

    def test_round_rect_steps_adaptive(self):
        steps = app.round_rect_steps
        self.assertEqual(steps(2), 6)
        self.assertEqual(steps(6), 6)
        self.assertEqual(steps(7), 8)
        self.assertEqual(steps(10), 8)
        self.assertEqual(steps(14), 10)
        self.assertEqual(steps(18), 10)
        self.assertEqual(steps(26), 12)
        self.assertEqual(steps(999), 12)
        # Precomputed units: 4 corners x (steps + 1) offsets,
        # cached and identical across calls.
        units = app._round_rect_units(12)
        self.assertEqual(len(units), 52)
        self.assertIs(units, app._round_rect_units(12))
        self.assertEqual(len(app._round_rect_units(6)), 28)
        # Unit offsets stay on the superellipse (|u| <= 1).
        for _corner, ux, uy in units:
            self.assertLessEqual(abs(ux), 1.0)
            self.assertLessEqual(abs(uy), 1.0)

    def test_dashboard_debounce_scales_with_deck(self):
        self.assertEqual(app.dashboard_debounce(0), (140, 700))
        self.assertEqual(app.dashboard_debounce(2000), (140, 700))
        self.assertEqual(app.dashboard_debounce(2001), (250, 1500))
        self.assertEqual(app.dashboard_debounce(8000), (250, 1500))
        self.assertEqual(app.dashboard_debounce(20000), (400, 3000))
        self.assertEqual(app.dashboard_debounce("junk"), (140, 700))

    def test_theme_generation_bumps(self):
        before = app.THEME_GENERATION
        try:
            app.apply_theme("night")
            self.assertEqual(app.THEME_GENERATION, before + 1)
            self.assertEqual(app.CURRENT_THEME, "night")
        finally:
            app.apply_theme("light")
        self.assertEqual(app.THEME_GENERATION, before + 2)


class StatsFileScaleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.deck = write_deck(self.tmp / "deck.md", 40)
        self.stats_file = self.tmp / "stats.json"

    def seed_stats(self, count=40):
        cards, _ = flashdrill.parse_text(
            self.deck.read_text(encoding="utf-8"), str(self.deck))
        stats = {c.id: {"right": 2, "wrong": 1, "ease": 2.5,
                        "interval": 6, "reps": 3,
                        "due": "2026-12-27",
                        "last_reviewed": "2026-12-20",
                        "question": c.question}
                 for c in cards[:count]}
        self.stats_file.write_text(json.dumps({
            "version": 3, "cards": stats,
            "daily": {"2026-12-27": {"reviewed": 5, "correct": 4}},
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        return cards

    def test_startup_parses_stats_file_once(self):
        self.seed_stats()
        calls = []
        orig = flashdrill._read_stats_payload

        def counted(path):
            calls.append(str(path))
            return orig(path)

        with mock.patch.object(flashdrill, "_read_stats_payload",
                               counted):
            state = app.AppState(stats_file=self.stats_file)
            self.assertEqual(
                state.daily["2026-12-27"]["reviewed"], 5)
            count, _missing = state.load_paths([self.deck])
        self.assertEqual(count, 40)
        self.assertEqual(len(state.stats), 40)
        self.assertEqual(state.daily["2026-12-27"]["correct"], 4)
        # Init + first load shared one parse (was three).
        self.assertEqual(len(calls), 1)
        # The duplicate payload is consumed, not retained.
        self.assertEqual(state._stats_payload_cache, (None, None))

    def test_changed_stats_file_is_reread(self):
        self.seed_stats()
        state = app.AppState(stats_file=self.stats_file)
        # Another process rewrites the file before the load.
        payload = json.loads(
            self.stats_file.read_text(encoding="utf-8"))
        payload["daily"]["2026-12-27"]["reviewed"] = 99
        self.stats_file.write_text(
            json.dumps(payload), encoding="utf-8")
        state.load_paths([self.deck])
        self.assertEqual(state.daily["2026-12-27"]["reviewed"], 99)

    def test_corrupt_stats_still_backed_up_and_healed(self):
        self.stats_file.write_bytes(b"{not json at all")
        state = app.AppState(stats_file=self.stats_file)
        count, _ = state.load_paths([self.deck])
        self.assertEqual(count, 40)
        self.assertEqual(state.stats, {})
        self.assertEqual(state.daily, {})
        backups = list(self.tmp.glob("stats.json.corrupt-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b"{not json at all")

    def test_legacy_v1_stats_still_migrate(self):
        self.stats_file.write_text(json.dumps({
            "Q0 word0": {"right": 3, "wrong": 1},
        }), encoding="utf-8")
        state = app.AppState(stats_file=self.stats_file)
        state.load_paths([self.deck])
        self.assertEqual(len(state.stats), 1)
        record = next(iter(state.stats.values()))
        self.assertEqual(record["right"], 3)

    def test_flush_writes_compact_roundtrippable_json(self):
        self.seed_stats()
        state = app.AppState(stats_file=self.stats_file)
        state.load_paths([self.deck])
        pretty_size = self.stats_file.stat().st_size
        state.flush_stats()
        raw = self.stats_file.read_text(encoding="utf-8")
        payload = json.loads(raw)
        self.assertEqual(payload["version"], 3)
        self.assertEqual(len(payload["cards"]), 40)
        self.assertNotIn("\n  ", raw)  # no indent padding
        self.assertLess(len(raw.encode("utf-8")), pretty_size)
        # Core readers parse the compact form identically.
        reloaded = flashdrill.load_stats(
            self.stats_file, state.cards)
        self.assertEqual(len(reloaded), 40)
        self.assertEqual(
            flashdrill.load_daily(self.stats_file)
            ["2026-12-27"]["reviewed"], 5)


class AggregateCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.deck = write_deck(self.tmp / "deck.md", 60)
        self.state = app.AppState(
            stats_file=self.tmp / "stats.json")
        self.state.load_paths([self.deck])

    def test_all_tags_cached_and_copied(self):
        first = self.state.all_tags()
        self.assertEqual(first["tag0"], 6)
        first["tag0"] = -1  # caller mutation must not poison
        self.assertEqual(self.state.all_tags()["tag0"], 6)
        # A reload (tag mutation path) invalidates.
        write_deck(self.deck, 10)
        self.state.load_paths([self.deck])
        self.assertEqual(self.state.all_tags()["tag0"], 1)

    def test_statistics_matches_dashboard_and_caches(self):
        stats = self.state.statistics()
        dash = self.state.dashboard()
        self.assertEqual(stats["total"], 60)
        self.assertEqual(stats["total"], dash["total"])
        self.assertEqual(stats["reviewed"], dash["reviewed_cards"])
        self.assertEqual(stats["due"], dash["due"])
        self.assertEqual(stats["right"], dash["right"])
        self.assertEqual(stats["accuracy"], dash["accuracy"])
        self.assertEqual(stats["tags"]["tag1"], 6)
        stats["tags"]["tag1"] = -1
        stats["dashboard"]["total"] = -1
        again = self.state.statistics()
        self.assertEqual(again["tags"]["tag1"], 6)
        self.assertEqual(again["dashboard"]["total"], 60)
        # A grade (revision bump) refreshes the summary.
        session = self.state.start_session()
        session.reveal()
        session.grade(3)
        self.assertEqual(self.state.statistics()["right"], 1)

    def test_stats_page_bundle_cached_per_revision(self):
        calls = []
        orig = flashdrill.statistics_page_data

        def counted(*args, **kwargs):
            calls.append(1)
            return orig(*args, **kwargs)

        with mock.patch.object(flashdrill,
                               "statistics_page_data", counted):
            data, badges = self.state.stats_page_bundle(20, None)
            again, _ = self.state.stats_page_bundle(20, None)
            self.assertEqual(len(calls), 1)
            self.assertEqual(data["total_cards"],
                             again["total_cards"])
            self.assertTrue(badges)
            # Goal change is a different bundle.
            self.state.stats_page_bundle(30, None)
            self.assertEqual(len(calls), 2)
            # A mutation invalidates via the revision.
            self.state.save_stats()
            self.state.stats_page_bundle(30, None)
            self.assertEqual(len(calls), 3)


class UndoScaleTests(unittest.TestCase):
    def make_session(self, daily_days=365, fail=False):
        cards = [app.Card(f"Q{i}", f"A{i}") for i in range(5)]
        stats = {f"other{i}": {"right": 1, "wrong": 0}
                 for i in range(5000)}
        from datetime import date, timedelta
        start = date(2024, 1, 1)
        daily = {(start + timedelta(days=i)).isoformat():
                 {"reviewed": i, "correct": i // 2}
                 for i in range(daily_days)}

        def on_grade(*_args):
            if fail:
                raise OSError("disk full")

        session = app.SessionController(
            cards, stats, on_grade=on_grade, daily=daily)
        return session, stats, daily

    def test_snapshot_carries_one_daily_entry(self):
        session, _stats, daily = self.make_session()
        session.reveal()
        session.grade(3)
        snap = session._undo_stack[-1]
        self.assertNotIn("daily", snap)
        self.assertIn("daily_key", snap)
        self.assertIn("daily_entry", snap)
        # History untouched apart from today.
        self.assertEqual(len(daily), 366 if snap["daily_entry"]
                         is None else 365)

    def test_undo_restores_record_daily_and_counters(self):
        session, stats, daily = self.make_session()
        card = session.current
        before_daily = dict(daily)
        session.reveal()
        session.grade(1)
        self.assertEqual(session.reviewed, 1)
        undone = session.undo()
        self.assertIs(undone, card)
        self.assertEqual(session.reviewed, 0)
        self.assertEqual(session.index, 0)
        self.assertTrue(session.revealed)
        self.assertNotIn(card.id, stats)
        self.assertEqual(daily, before_daily)
        # Other records were never copied or disturbed.
        self.assertEqual(len(stats), 5000)

    def test_grade_save_failure_rolls_back_daily_entry(self):
        session, stats, daily = self.make_session(fail=True)
        before_daily = {k: dict(v) for k, v in daily.items()}
        session.reveal()
        with self.assertRaises(OSError):
            session.grade(3)
        self.assertEqual(daily, before_daily)
        self.assertFalse(session.can_undo)
        self.assertEqual(session.reviewed, 0)

    def test_undo_save_failure_rolls_back(self):
        session, stats, daily = self.make_session()
        session.reveal()
        session.grade(3)
        graded_daily = {k: dict(v) for k, v in daily.items()}

        def fail(*_args):
            raise OSError("disk full")

        session.on_grade = fail
        with self.assertRaises(OSError):
            session.undo()
        self.assertTrue(session.can_undo)
        self.assertEqual(session.reviewed, 1)
        self.assertEqual(daily, graded_daily)
        self.assertIn(session.cards[0].id, stats)


class LargeDeckHeadlessTests(unittest.TestCase):
    """20,000 cards, loose thresholds (order-of-magnitude only)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        lines = []
        for i in range(20000):
            lines.append(
                f"## 單字{i} word{i} 生物學\n定義{i} definition {i}\n"
                f"Tags: tag{i % 50}\n")
        cls.deck.write_text("\n".join(lines), encoding="utf-8")
        cls.state = app.AppState(
            stats_file=cls.tmp / "stats.json")

    def test_20k_load_search_browser_save(self):
        state = self.state
        start = time.perf_counter()
        count, _ = state.load_paths([self.deck])
        load_s = time.perf_counter() - start
        self.assertEqual(count, 20000)
        self.assertLess(load_s, 15.0)

        state.search("word19999")  # warm the haystacks
        start = time.perf_counter()
        for _ in range(5):
            hits = state.search("生物學")
        search_s = (time.perf_counter() - start) / 5
        self.assertEqual(len(hits), 20000)
        self.assertLess(search_s, 0.5)

        start = time.perf_counter()
        rows = state.browser_cards("", "accuracy")
        self.assertEqual(len(rows), 20000)
        self.assertLess(time.perf_counter() - start, 2.0)

        state.all_tags()
        start = time.perf_counter()
        for _ in range(20):
            state.all_tags()
        self.assertLess(time.perf_counter() - start, 0.5)

        state.statistics()
        start = time.perf_counter()
        for _ in range(20):
            state.statistics()
        self.assertLess(time.perf_counter() - start, 0.5)

        start = time.perf_counter()
        state.flush_stats()
        self.assertLess(time.perf_counter() - start, 3.0)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV385Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = write_deck(cls.tmp / "deck.md", 1500)
        cls.app = app.FlashdrillApp(
            state=app.AppState(stats_file=cls.tmp / "stats.json"),
            settings_file=cls.tmp / "settings.json")
        cls.app.geometry("1040x1000+0+0")
        cls.app._load([cls.deck])
        cls.app._start_session("fade")
        cls.pump(0.8)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.app.destroy()
        except Exception:
            pass
        app.apply_theme("light")
        app.set_ui_scale(1.0)
        app.KEY_REPEAT_GUARD.clear()

    @classmethod
    def pump(cls, seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            cls.app.update()
            time.sleep(0.01)

    def setUp(self):
        a = self.app
        app.KEY_REPEAT_GUARD.clear()
        while a._close_top_sheet():
            pass
        if a._active_popover is not None:
            a._active_popover.close()
        a.geometry("1040x1000+0+0")
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.5)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a._active_popover is not None:
            a._active_popover.close()
        app.KEY_REPEAT_GUARD.clear()
        a._flush_pending_saves()
        self.pump(0.2)

    # -- the scroll wall bug --------------------------------------
    def test_search_scroll_extends_chunk(self):
        a = self.app
        a._open_search()
        self.pump(0.5)
        listbox = a._search_listbox
        self.assertEqual(len(a._search_results), 1500)
        self.assertEqual(listbox.size(), app.SEARCH_RENDER_CHUNK)
        self.assertFalse(a.session.revealed)
        # Wheel/scrollbar to the bottom of what exists: the
        # chunk extends instead of walling at row 300.
        listbox.yview_moveto(1.0)
        self.pump(0.3)
        self.assertEqual(listbox.size(), 600)
        self.assertEqual(a._search_rendered, 600)
        # No duplicate rows from the extension.
        self.assertNotEqual(listbox.get(0), listbox.get(300))
        self.assertIn("Q300", listbox.get(300))
        listbox.yview_moveto(1.0)
        self.pump(0.3)
        self.assertEqual(listbox.size(), 900)
        self.assertFalse(a.session.revealed)
        a._close_top_sheet()
        self.pump(0.3)

    def test_browser_scroll_extends_chunk(self):
        a = self.app
        a._open_browser()
        self.pump(0.5)
        listbox = a._browser_listbox
        self.assertEqual(len(a._browser_cards), 1500)
        self.assertEqual(listbox.size(), app.SEARCH_RENDER_CHUNK)
        listbox.yview_moveto(1.0)
        self.pump(0.3)
        self.assertEqual(listbox.size(), 600)
        self.assertEqual(a._browser_rendered, 600)
        self.assertNotEqual(listbox.get(0), listbox.get(300))
        a._close_top_sheet()
        self.pump(0.3)

    # -- repaint memoisation --------------------------------------
    def count_delete_all(self, widget):
        calls = []
        orig = widget.delete

        def counted(*args):
            if args and args[0] == "all":
                calls.append(1)
            return orig(*args)

        widget.delete = counted
        return calls, orig

    def test_button_unchanged_configure_skips_repaint(self):
        a = self.app
        btn = a.btn_more
        self.pump(0.3)
        calls, orig = self.count_delete_all(btn)
        try:
            btn.configure(text=btn._text, state=btn._state)
            btn._draw()
            self.assertEqual(calls, [])
            # A real change repaints.
            btn.configure(text=btn._text + " ")
            self.assertTrue(calls)
            btn.configure(text=btn._text.rstrip())
            calls.clear()
            # A theme flip repaints even with identical fields.
            app.apply_theme("night")
            btn._draw()
            self.assertTrue(calls)
        finally:
            btn.delete = orig
            app.apply_theme("light")
            btn._draw()
            a._draw_dashboard(force=True)
            self.pump(0.3)

    def test_dashboard_identical_repaint_skips(self):
        a = self.app
        a._draw_dashboard(force=True)
        self.pump(0.3)
        items = len(a.dashboard.find_all())
        self.assertGreater(items, 10)
        self.assertLess(items, 80)  # bounded canvas, no growth
        calls, orig = self.count_delete_all(a.dashboard)
        try:
            a._draw_dashboard_now()
            a._draw_dashboard_now()
            self.assertEqual(calls, [])
            self.assertEqual(len(a.dashboard.find_all()), items)
            # A data mutation repaints.
            a.state.save_stats()
            a._draw_dashboard_now()
            self.assertTrue(calls)
        finally:
            a.dashboard.delete = orig
            self.pump(0.3)

    def test_stats_page_identical_repaint_skips(self):
        a = self.app
        a._open_stats_page()
        self.pump(0.8)
        canvas = a._stats_page_canvas
        a._draw_stats_page(canvas)
        items = len(canvas.find_all())
        self.assertGreater(items, 50)
        calls, orig = self.count_delete_all(canvas)
        try:
            a._draw_stats_page(canvas)
            self.assertEqual(calls, [])
            self.assertEqual(len(canvas.find_all()), items)
        finally:
            canvas.delete = orig
            a._stats_page_window.destroy()
            a._stats_page_window = None
            self.pump(0.3)

    # -- grade feedback latency (loose) ----------------------------
    def test_reveal_grade_stays_snappy_and_button_only(self):
        a = self.app
        self.assertFalse(a.session.revealed)
        start = time.perf_counter()
        for _ in range(10):
            a._reveal()
            self.assertTrue(a.session.revealed)
            a._grade(3)
            self.assertFalse(a.session.revealed)
        elapsed = time.perf_counter() - start
        # 10 reveal+grade cycles, very loose bound.
        self.assertLess(elapsed, 5.0)
        self.pump(0.6)
        a._flush_pending_saves()


if __name__ == "__main__":
    unittest.main()
