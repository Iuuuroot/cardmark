"""v3.7.2 desktop QA fixes: layout, transitions, corrupt settings,
save-failure rollback, MC/exam guards, popover, custom sheets.

Headless logic tests always run; GUI tests run under Xvfb/a real
display and skip cleanly without one.
"""
import json
import math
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


def cards(n=6):
    return [flashdrill.Card(f"Q{i}", f"A{i}") for i in range(n)]


class SettingsCleanTests(unittest.TestCase):
    def test_unhashable_theme_language_heal(self):
        cleaned = app.clean_settings(
            {"theme": ["night"], "language": {"x": 1}})
        self.assertEqual(cleaned["theme"], "light")
        self.assertEqual(cleaned["language"], "zh")
        self.assertEqual(app.normalize_theme(["night"]), "light")
        self.assertEqual(app.translate(["zh"], "cancel"), "取消")

    def test_recent_decks_must_be_list_of_str(self):
        self.assertEqual(app.clean_settings(
            {"recent_decks": "/etc"})["recent_decks"], [])
        self.assertEqual(app.clean_settings(
            {"recent_decks": ["/a.md", 3, ["/b.md"], "/a.md", ""]}
        )["recent_decks"], ["/a.md"])

    def test_best_scores_drop_nan_inf_bool_negative(self):
        cleaned = app.clean_settings({
            "blocks_best": float("nan"),
            "sprint_best": float("inf"),
            "match_best_6": -3,
            "match_best_8": True,
            "match_best_10": 42.5})
        self.assertNotIn("blocks_best", cleaned)
        self.assertNotIn("sprint_best", cleaned)
        self.assertNotIn("match_best_6", cleaned)
        self.assertNotIn("match_best_8", cleaned)
        self.assertEqual(cleaned["match_best_10"], 42.5)

    def test_non_utf8_settings_and_atomic_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            path.write_bytes(b"\xff\xfe{}")
            self.assertEqual(app.load_settings(path), {})
            app.save_settings({"theme": "night", "language": "en",
                               "blocks_best": float("nan")}, path)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["theme"], "night")
            self.assertNotIn("blocks_best", data)
            self.assertEqual(
                [p.name for p in Path(tmp).glob("*.tmp")], [])

    def test_atomic_write_failure_keeps_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            path.write_text('{"theme": "light"}', encoding="utf-8")
            with mock.patch.object(app.os, "replace",
                                   side_effect=OSError("disk")):
                with self.assertRaises(OSError):
                    app.atomic_write_text(path, '{"theme": "night"}')
            self.assertIn("light", path.read_text(encoding="utf-8"))
            self.assertEqual(
                [p.name for p in Path(tmp).glob("*.tmp")], [])


class GradeRollbackTests(unittest.TestCase):
    def test_grade_save_failure_rolls_back_then_counts_once(self):
        deck, stats, daily = cards(2), {}, {}
        session = app.SessionController(
            deck, stats, daily=daily,
            on_grade=mock.Mock(side_effect=OSError("disk")))
        session.reveal()
        with self.assertRaises(OSError):
            session.grade(3)
        self.assertEqual((session.index, session.reviewed), (0, 0))
        self.assertEqual(stats, {})
        self.assertEqual(daily, {})
        self.assertTrue(session.revealed)
        self.assertFalse(session.can_undo)
        session.on_grade = lambda *a: None
        self.assertIsNotNone(session.grade(3))
        self.assertEqual(session.reviewed, 1)
        self.assertEqual(stats[deck[0].id]["right"], 1)

    def test_undo_save_failure_rolls_back(self):
        deck, stats = cards(2), {}
        session = app.SessionController(deck, stats)
        session.reveal()
        session.grade(3)
        session.on_grade = mock.Mock(side_effect=OSError("disk"))
        with self.assertRaises(OSError):
            session.undo()
        self.assertEqual(session.index, 1)
        self.assertEqual(session.reviewed, 1)
        self.assertTrue(session.can_undo)


class AnimatorIsolationTests(unittest.TestCase):
    def test_bad_entry_removed_loop_continues(self):
        class FakeRoot:
            def __init__(self):
                self.calls = []

            def after(self, ms, cb):
                self.calls.append(cb)
                return len(self.calls)

        root = FakeRoot()
        animator = app.Animator(root)
        animator.animate("bad", 0, 1, 1000, app.IOS_EASE,
                         mock.Mock(side_effect=RuntimeError("boom")))
        animator.animate("good", 0, 1, 1000, app.IOS_EASE,
                         lambda v: None)
        animator._tick()  # must not raise
        self.assertNotIn("bad", animator._entries)
        self.assertIn("good", animator._entries)
        self.assertIsNotNone(animator._after_id)


class CorruptFilesTests(unittest.TestCase):
    def test_non_utf8_deck_and_stats_skipped_with_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "bad.md").write_bytes(b"\xff\xfe## Q\nA\n")
            (tmp / "ok.md").write_text("## Q1\nA1\n",
                                       encoding="utf-8")
            (tmp / "stats.json").write_bytes(b"\xff\xfe{}")
            state = app.AppState(stats_file=tmp / "stats.json")
            count, missing = state.load_paths(
                [tmp / "bad.md", tmp / "ok.md"])
            self.assertEqual((count, missing), (1, []))
            self.assertTrue(any("bad.md" in w
                                for w in state.load_warnings))
            self.assertEqual(state.stats, {})

    def test_appstate_save_stats_atomic_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            state = app.AppState(stats_file=path)
            state.stats = {"x": {"right": 1}}
            state.daily = {"2026-12-27": {"reviewed": 1,
                                           "correct": 1}}
            state.save_stats()
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["version"], 3)
            self.assertEqual(data["cards"]["x"]["right"], 1)
            self.assertEqual(
                [p.name for p in Path(tmp).glob("*.tmp")], [])


class SourceTokenTests(unittest.TestCase):
    def test_no_native_messagebox_or_menu(self):
        self.assertNotIn("messagebox", SRC)
        self.assertNotIn("tk.Menu", SRC)
        self.assertIn("filedialog", SRC)  # file dialogs stay

    def test_layout_tokens(self):
        self.assertIn("winfo_screenwidth", SRC)
        self.assertIn("_dashboard_target_height", SRC)
        self.assertIn("_place_adjust", SRC)
        self.assertIn("max_row = 46 if win_h < 800", SRC)

    def test_popover_and_dropdown_tokens(self):
        self.assertIn("_visible_rows", SRC)
        self.assertIn("_max_scroll", SRC)
        self.assertIn('self.bind("<space>", lambda _e: self._open()'
                      ' or "break"', SRC)
        self.assertIn("plain_key_event(_e)", SRC)

    def test_huninn_coverage_tokens(self):
        self.assertIn('font=self._ui_font("字", 17)', SRC)  # v3.8.4 row a11y
        self.assertIn("font=font or (FONT_CJK, 14)", SRC)
        self.assertIn("def _label_font", SRC)

    def test_version_unchanged(self):
        self.assertEqual(app.__version__, flashdrill.__version__)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiQaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        deck = cls.tmp / "deck.md"
        deck.write_text(
            "\n".join(f"## Q{i}\n{'長答案 ' * 40}{i}\n"
                      for i in range(12)), encoding="utf-8")
        cls.deck = deck
        cls.state = app.AppState(
            stats_file=cls.tmp / "stats.json")
        cls.app = app.FlashdrillApp(
            state=cls.state,
            settings_file=cls.tmp / "settings.json")
        cls.app._load([deck])
        cls.pump(0.6)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.app.destroy()
        except Exception:
            pass
        app.apply_theme("light")

    @classmethod
    def pump(cls, seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            cls.app.update()
            time.sleep(0.01)

    def setUp(self):
        a = self.app
        a.geometry("1040x1000")
        if a._adjust_open:
            a._toggle_adjust()
        a._start_session("fade")
        self.pump(0.5)

    def test_layout_default_min_adjust_mc(self):
        a = self.app
        self.assertGreater(a.card_outer.winfo_height(), 120)
        a.geometry("760x720")
        self.pump(0.5)
        self.assertGreater(a.card_outer.winfo_height(), 120)
        self.assertFalse(a.dashboard.winfo_ismapped())
        a._toggle_adjust()
        self.pump(0.3)
        self.assertGreater(a.card_outer.winfo_height(), 120)
        self.assertTrue(a.adjust_panel.winfo_ismapped())
        a._toggle_adjust()
        a.geometry("1040x1000")
        self.pump(0.4)
        a._toggle_multiple_choice()
        self.pump(0.5)
        self.assertFalse(a.dashboard.winfo_ismapped())
        self.assertGreater(a.card_outer.winfo_height(), 120)
        self.assertTrue(all(b.winfo_height() <= 84
                            for b in a.mc_buttons))
        self.assertTrue(all(len(b._text) < 200
                            for b in a.mc_buttons))
        a.geometry("760x720")
        self.pump(0.5)
        self.assertGreater(a.card_outer.winfo_height(), 40)
        self.assertTrue(all(b.winfo_height() <= 46
                            for b in a.mc_buttons
                            if b.winfo_ismapped()))

    def test_transition_race_and_repeat_guards(self):
        a = self.app
        a._show_hint()
        a._show_hint()
        self.pump(0.5)
        self.assertTrue(a.session.hint_shown)
        self.assertFalse(a.session.revealed)
        a._reveal()
        self.pump(0.05)  # interrupt the flip with a grade slide
        a._grade(3)
        self.pump(0.9)
        self.assertEqual(
            (a._card_scale, a._card_fade, a._card_dx),
            (1.0, 1.0, 0.0))
        a._reveal()
        self.pump(0.6)
        index = a.session.index
        a._reveal()  # repeat: no re-flip, no advance
        self.pump(0.2)
        self.assertEqual(a.session.index, index)

    def test_theme_rebuild_switch_and_exam_timer(self):
        a = self.app
        a.var_shuffle.set(True)
        self.pump(0.5)
        self.assertGreater(a.sw_shuffle._t, 0.9)
        a._start_exam(4, 10)
        self.pump(0.3)
        a._toggle_theme()
        self.pump(0.5)
        self.assertEqual(a.theme, "night")
        self.assertTrue(a.var_shuffle.get())
        self.assertEqual(a.sw_shuffle._t, 1.0)
        # exactly one pending exam tick in the registry
        self.assertEqual(len(a._after_ids), 1)
        a._toggle_theme()
        self.pump(0.5)
        self.assertEqual(a.theme, "light")
        self.assertEqual(len(a._after_ids), 1)
        a.var_shuffle.set(False)

    def test_exam_finished_latch_and_undo_guard(self):
        a = self.app
        a._toggle_multiple_choice()
        self.pump(0.4)
        index = a.session.index
        a._undo_grade()
        self.assertEqual(a.session.index, index)
        a._start_exam(4, 10)
        self.pump(0.4)
        a._finish_exam(time_up=True)
        self.pump(0.3)
        self.assertTrue(a._exam_finished)
        reviewed = a.session.reviewed
        a._reveal()
        a._grade(3)
        a._undo_grade()
        self.assertFalse(a.session.revealed)
        self.assertEqual(a.session.reviewed, reviewed)
        for widget in list(a.winfo_children()):
            if widget.winfo_class() == "Toplevel":
                widget.destroy()

    def test_popover_clamp_empty_and_flash_toast(self):
        a = self.app
        items = [(f"項目{i}", "checkmark", "", lambda: None)
                 for i in range(40)]
        pop = app.RoundedPopover(a, a.btn_open, items)
        self.pump(0.4)
        self.assertLessEqual(pop.winfo_height(), 600)
        self.assertLess(pop._visible_rows, 40)
        pop._scroll_by(3)
        self.assertEqual(pop._scroll, 3)
        pop.close()
        self.assertIsNone(a._active_popover)
        empty = app.RoundedPopover(a, a.btn_open, [])
        self.pump(0.3)
        empty._move(1)  # no modulo-by-zero
        self.assertEqual(empty.hover, -1)
        empty.close()
        a._flash_summary("第一則")
        a._flash_summary("第二則")
        self.pump(0.2)
        self.assertTrue(a._toast.winfo_ismapped())
        self.assertEqual(a.lbl_summary.cget("text"), "第二則")

    def test_switch_release_outside_cancels(self):
        a = self.app
        before = a.var_shuffle.get()

        class Event:
            def __init__(self, x, y):
                self.x, self.y = x, y

        a.sw_shuffle._on_press(Event(10, 10))
        a.sw_shuffle._on_release(Event(-50, -50))
        self.pump(0.3)
        self.assertEqual(a.var_shuffle.get(), before)


if __name__ == "__main__":
    unittest.main()
