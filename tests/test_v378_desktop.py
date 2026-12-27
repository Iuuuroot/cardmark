"""v3.7.8 desktop visual polish: one shadow/hairline recipe,
night dashboard icon contrast, vector goal glyph (no emoji),
faster theme flips (cached dashboard aggregates, preserved
window geometry, named fonts), debounced cold dashboard repaint
after grading a large deck, sheet title badge left of the title,
and a today row that fits narrow widths without painting under
the start pill.

Headless logic tests always run; GUI tests run under Xvfb/a real
display and skip cleanly without one.
"""
import os
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class VisualTokenTests(unittest.TestCase):
    def tearDown(self):
        app.apply_theme("light")

    def test_one_shadow_recipe_everywhere(self):
        offsets = [offset for offset, _ in app.SHADOW_LAYERS]
        self.assertEqual(offsets, sorted(offsets, reverse=True))
        for theme in ("light", "night"):
            app.apply_theme(theme)
            layers = app.shadow_layers()
            self.assertEqual([o for o, _ in layers], offsets)
            # Shades deepen toward the shadow token layer by layer.
            blends = [app.contrast_ratio(shade, app.COLORS["bg"])
                      for _, shade in layers]
            self.assertEqual(blends, sorted(blends))
        # Card, panel, popover and dashboard all paint the shared
        # recipe; no surface keeps its own offset/blend tuple.
        self.assertGreaterEqual(SRC.count("draw_soft_shadow("), 5)
        for stale in ("(16, lerp_color", "(12, lerp_color",
                      "(10, lerp_color"):
            self.assertNotIn(stale, SRC)
        self.assertEqual(app.HAIRLINE_W, 1.0)
        self.assertGreaterEqual(SRC.count("width=HAIRLINE_W"), 6)

    def test_night_dashboard_icon_contrast(self):
        for name, tokens in app.THEMES.items():
            panel = tokens["panel"]
            # Primary glyph tone clears 4.5:1 on the panel…
            self.assertGreaterEqual(
                app.contrast_ratio(tokens["muted"], panel), 4.5, name)
            # …and the quieter secondary keeps a 3:1 floor instead
            # of sinking into the night panel (was ~2:1).
            secondary = app.icon_secondary(tokens["muted"], panel)
            self.assertGreaterEqual(
                app.contrast_ratio(secondary, panel), 3.0, name)
            self.assertGreaterEqual(
                app.contrast_ratio(tokens["faint"], panel), 4.0, name)
        # Night hairline actually separates panel from field.
        night = app.THEMES["night"]
        self.assertGreaterEqual(
            app.contrast_ratio(night["hairline"], night["panel"]),
            1.55)

    def test_goal_copy_has_no_emoji(self):
        for lang in ("zh", "en"):
            for key in ("goal_reached", "stats_goal_reached",
                        "plan_status_done", "today_empty",
                        "reminder_today_done"):
                text = app.translate(lang, key, today=1, goal=1,
                                     streak=1)
                self.assertNotIn("🎉", text, (lang, key))
        self.assertEqual(
            app.without_leading_emoji("🎉 今日目標達成！"),
            "今日目標達成！")
        self.assertEqual(app.without_leading_emoji("✓ done"), "done")
        self.assertEqual(app.without_leading_emoji("plain"), "plain")
        # The vector glyphs exist in the shared icon registry.
        self.assertIn("complete", app.ICONS)
        self.assertIn("target", app.ICONS)
        self.assertIn('draw_icon(toast, "checkmark"', SRC)

    def test_ellipsize_to_width(self):
        measure = lambda t: len(t) * 10  # noqa: E731
        self.assertEqual(
            app.ellipsize_to_width("abc", 100, measure), "abc")
        fitted = app.ellipsize_to_width("abcdefghij", 35, measure)
        self.assertTrue(fitted.endswith("…"))
        self.assertLessEqual(measure(fitted), 35)
        self.assertEqual(app.ellipsize_to_width("abc", 0, measure), "")


class DashboardCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        deck = self.tmp / "deck.md"
        deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(200)),
            encoding="utf-8")
        self.state = app.AppState(stats_file=self.tmp / "stats.json")
        self.state.load_paths([deck])
        self.calls = {"dashboard": 0, "forecast": 0, "today": 0}
        self._orig = (app.flashdrill.dashboard_stats,
                      app.flashdrill.study_plan_forecast,
                      app.flashdrill.today_recommendation)

        def wrap(name, fn):
            def counted(*args, **kwargs):
                self.calls[name] += 1
                return fn(*args, **kwargs)
            return counted

        (app.flashdrill.dashboard_stats,
         app.flashdrill.study_plan_forecast,
         app.flashdrill.today_recommendation) = (
            wrap("dashboard", self._orig[0]),
            wrap("forecast", self._orig[1]),
            wrap("today", self._orig[2]))

    def tearDown(self):
        (app.flashdrill.dashboard_stats,
         app.flashdrill.study_plan_forecast,
         app.flashdrill.today_recommendation) = self._orig

    def test_bundle_computes_once_per_revision(self):
        self.assertFalse(self.state.dashboard_cache_fresh(None))
        first = self.state.dashboard_bundle(None)
        self.assertTrue(self.state.dashboard_cache_fresh(None))
        for _ in range(5):
            again = self.state.dashboard_bundle(None)
        self.assertEqual(again[0]["total"], first[0]["total"])
        # One O(deck) pass total, however many repaints (forecast
        # counts twice per cold bundle: core today_recommendation
        # computes its own forecast internally).
        self.assertEqual(self.calls,
                         {"dashboard": 1, "forecast": 1, "today": 1})  # v3.8.5
        # Callers cannot mutate the cached aggregate.
        again[0]["total"] = -1
        again[2]["cards"].clear()
        fresh = self.state.dashboard_bundle(None)
        self.assertEqual(fresh[0]["total"], 200)
        self.assertTrue(fresh[2]["cards"])
        # A mutation (grade/favourite/…) invalidates via save_stats.
        self.state.save_stats()
        self.assertFalse(self.state.dashboard_cache_fresh(None))
        self.state.dashboard_bundle(None)
        self.assertEqual(self.calls["dashboard"], 2)

    def test_plan_change_recomputes_only_plan_parts(self):
        self.state.dashboard_bundle(None)
        plan = {"daily_new": 5, "daily_review": 10}
        self.state.dashboard_bundle(plan)
        self.assertEqual(self.calls["dashboard"], 1)
        self.assertEqual(self.calls["forecast"], 3)  # v3.8.5
        self.assertEqual(self.calls["today"], 2)
        self.assertTrue(self.state.dashboard_cache_fresh(plan))


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV378Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(30)),
            encoding="utf-8")
        cls.app = app.FlashdrillApp(
            state=app.AppState(stats_file=cls.tmp / "stats.json"),
            settings_file=cls.tmp / "settings.json")
        cls.app._load([cls.deck])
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
        while a._close_top_sheet():
            pass
        if a._adjust_open:
            a._toggle_adjust()
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000")
        a.daily_goal = 20
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.6)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000")
        a._flush_pending_saves()
        self.pump(0.3)

    def canvas_texts(self):
        canvas = self.app.dashboard
        return [canvas.itemcget(item, "text")
                for item in canvas.find_all()
                if canvas.type(item) == "text"]

    def test_sheet_badge_left_of_title(self):
        a = self.app
        for opener, attr in ((a._open_search, "_search_dialog"),
                             (a._open_more, "_more_dialog"),
                             (a._open_shortcuts, "_shortcuts_dialog")):
            opener()
            self.pump(0.5)
            window = getattr(a, attr)
            self.assertIsNotNone(window, attr)
            title = window._sheet_title_label
            badges = [w for w in title.master.winfo_children()
                      if isinstance(w, app.IconBadge)]
            self.assertEqual(len(badges), 1, attr)
            badge = badges[0]
            # Badge first, one shared gap, centres aligned.
            self.assertLess(badge.winfo_x(), title.winfo_x(), attr)
            gap = title.winfo_x() - (badge.winfo_x()
                                     + badge.winfo_width())
            self.assertEqual(gap, app.SHEET_BADGE_GAP, attr)
            badge_cy = badge.winfo_y() + badge.winfo_height() / 2
            title_cy = title.winfo_y() + title.winfo_height() / 2
            self.assertLessEqual(abs(badge_cy - title_cy), 2, attr)
            while a._close_top_sheet():
                self.pump(0.2)

    def test_theme_flip_preserves_geometry_and_cache(self):
        a = self.app
        a.geometry("900x1000")
        self.pump(0.5)
        a._draw_dashboard(force=True)  # warm the aggregate cache
        self.assertTrue(
            a.state.dashboard_cache_fresh(a.study_plan))
        calls = []
        orig = app.flashdrill.dashboard_stats

        def counted(*args, **kwargs):
            calls.append(1)
            return orig(*args, **kwargs)

        app.flashdrill.dashboard_stats = counted
        try:
            a._toggle_theme()
            self.pump(0.5)
            self.assertEqual(a.theme, "night")
            # Window size survives the flip; aggregates not recomputed.
            self.assertEqual(a.winfo_width(), 900)
            self.assertEqual(a.winfo_height(), 1000)
            self.assertEqual(calls, [])
            a._toggle_theme()
            self.pump(0.5)
            self.assertEqual(a.theme, "light")
            self.assertEqual(a.winfo_width(), 900)
            self.assertEqual(calls, [])
        finally:
            app.flashdrill.dashboard_stats = orig

    def test_grade_debounces_cold_dashboard(self):
        a = self.app
        a._draw_dashboard(force=True)
        self.assertTrue(a.state.dashboard_cache_fresh(a.study_plan))
        reviewed_before = a.state.dashboard()["today_reviewed"]
        a._reveal()
        self.pump(0.7)
        a._grade(3)
        # The grade frame does not pay the O(deck) repaint: a
        # debounce is pending and the cache is cold until it fires.
        self.assertEqual(a._dashboard_after_kind, "debounce")
        self.assertFalse(a.state.dashboard_cache_fresh(a.study_plan))
        self.pump(0.5)
        self.assertIsNone(a._dashboard_after_kind)
        self.assertTrue(a.state.dashboard_cache_fresh(a.study_plan))
        self.assertTrue(
            any(f"今天已複習 {reviewed_before + 1} 張" in text
                for text in self.canvas_texts()),
            self.canvas_texts())

    def test_goal_reached_vector_not_emoji(self):
        a = self.app
        a.daily_goal = 1
        a._draw_dashboard(force=True)
        a._reveal()
        self.pump(0.7)
        a._grade(3)
        self.pump(0.6)
        texts = self.canvas_texts()
        self.assertTrue(any("今日目標達成" in text for text in texts),
                        texts)
        self.assertFalse(any("🎉" in text for text in texts), texts)

    def test_today_row_narrow_width_no_overlap(self):
        a = self.app
        long_deck = self.tmp / (
            "a-very-long-deck-name-for-narrow-windows-0123456789.md")
        long_deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(30)),
            encoding="utf-8")
        try:
            a._load([long_deck])
            a._on_language(1)  # English copy is the long one
            a.geometry("760x1000")
            self.pump(0.8)
            a._draw_dashboard(force=True)
            self.pump(0.3)
            canvas = a.dashboard
            w = canvas.winfo_width()
            pill = a._today_rects["start"]
            self.assertLessEqual(pill[2], w - app.DASH_PAD + 1)
            for item in canvas.find_all():
                if canvas.type(item) != "text":
                    continue
                x0, y0, x1, y1 = canvas.bbox(item)
                # Nothing paints past the content column…
                self.assertLessEqual(x1, w - app.DASH_PAD + 2,
                                     canvas.itemcget(item, "text"))
                # …and today-row text never runs under the pill.
                if y0 >= 180 and x0 < pill[0]:
                    self.assertLessEqual(
                        x1, pill[0] - 8,
                        canvas.itemcget(item, "text"))
            texts = self.canvas_texts()
            # Heading stays whole at minimum width (deck name yields).
            self.assertIn("Today's picks", texts)
        finally:
            if a.language != "zh":
                a._on_language(0)
            a.geometry("1040x1000")
            a._load([self.deck])
            self.pump(0.6)


if __name__ == "__main__":
    unittest.main()
