"""v3.8.1 desktop polish: statistics / mode / exam screens,
import feedback, and error-recovery hints.

Locked here: toast kinds (a failure never wears the success
check, warnings/errors linger longer), the mode summary shows
the scope size and an empty scope explains itself, the exam
sheet validates inline instead of silently defaulting and the
countdown only turns red in the last minute, the statistics
page uses the CJK face for CJK metrics / an em dash for
no-review accuracy / Less-More heatmap labels, Quizlet import
disables confirm at zero cards, and import/export/load
failures carry a recovery hint in both languages.  Only the
Show-answer button reveals.

Headless logic tests always run; GUI tests run under Xvfb/a
real display and skip cleanly without one.
"""
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")

NEW_KEYS = (
    "load_missing", "export_failed", "scope_count",
    "action_failed", "exam_available", "exam_invalid",
    "exam_no_missed", "exam_missed_more", "import_failed",
    "quizlet_failed", "stats_heatmap_less", "stats_heatmap_more",
)
RECOVERY_KEYS = (
    "save_failed", "load_missing", "export_failed",
    "action_failed", "backup_bad", "share_bad", "import_failed",
    "import_none", "quizlet_failed", "exam_invalid",
)


def placeholders(text):
    return sorted(re.findall(r"\{(\w+)\}", text))


class ToastKindTests(unittest.TestCase):
    def test_inference_never_defaults_to_check(self):
        self.assertEqual(app.toast_kind("✓ 已匯入 2 張"), "success")
        self.assertEqual(app.toast_kind("⚠ 困難卡"), "warning")
        self.assertEqual(app.toast_kind("儲存失敗"), "info")
        self.assertEqual(app.toast_kind(""), "info")

    def test_explicit_kind_wins_and_junk_falls_back(self):
        self.assertEqual(
            app.toast_kind("✓ x", kind="error"), "error")
        self.assertEqual(
            app.toast_kind("儲存失敗", kind="error"), "error")
        self.assertEqual(
            app.toast_kind("✓ x", kind="bogus"), "success")
        self.assertEqual(app.toast_kind("x", kind=None), "info")

    def test_glyphs_and_durations(self):
        self.assertEqual(app.TOAST_ICONS["success"], "checkmark")
        self.assertNotEqual(app.TOAST_ICONS["warning"],
                            app.TOAST_ICONS["success"])
        self.assertNotEqual(app.TOAST_ICONS["error"],
                            app.TOAST_ICONS["success"])
        for icon in app.TOAST_ICONS.values():
            self.assertIn(icon, app.ICONS)
        # Recovery hints stay up longer than confirmations.
        self.assertGreater(app.TOAST_DURATIONS["warning"],
                           app.TOAST_DURATIONS["success"])
        self.assertGreater(app.TOAST_DURATIONS["error"],
                           app.TOAST_DURATIONS["warning"])

    def test_failure_call_sites_carry_a_kind(self):
        self.assertNotIn(
            '_flash_summary(self._t("save_failed"))', SRC)
        # v3.10.422: save-failure sites funnel through
        # _warn_save_failed (once per episode, kind="error"
        # inside), so count the helper calls too.
        self.assertGreaterEqual(
            SRC.count('kind="error"')
            + SRC.count("self._warn_save_failed()"), 8)
        self.assertIn("def _warn_save_failed", SRC)
        self.assertGreaterEqual(
            SRC.count('kind="warning"'), 20)


class ExamConfigTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(app.parse_exam_config("8", "10", 16),
                         (8, 10.0, False))
        self.assertEqual(app.parse_exam_config(" 16 ", "1.5", 16),
                         (16, 1.5, False))
        self.assertEqual(app.parse_exam_config("1", "180", 16),
                         (1, 180.0, False))

    def test_invalid_never_silently_defaults(self):
        for count, minutes in (("", "10"), ("abc", "10"),
                               ("0", "10"), ("17", "10"),
                               ("-1", "10"), ("8", ""),
                               ("8", "x"), ("8", "0"),
                               ("8", "181"), ("8", "nan"),
                               ("8", "inf"), (None, None)):
            _c, _m, error = app.parse_exam_config(
                count, minutes, 16)
            self.assertTrue(error, (count, minutes))
        self.assertNotIn("count, minutes = 20, 10.0", SRC)

    def test_urgent_only_last_minute(self):
        self.assertFalse(app.exam_urgent(600))
        self.assertFalse(app.exam_urgent(61))
        self.assertTrue(app.exam_urgent(60))
        self.assertTrue(app.exam_urgent(1))
        self.assertFalse(app.exam_urgent(0))


class RecoveryCopyTests(unittest.TestCase):
    def test_bilingual_parity_and_placeholders(self):
        self.assertEqual(set(app.STRINGS["zh"]),
                         set(app.STRINGS["en"]))
        for key in NEW_KEYS:
            self.assertIn(key, app.STRINGS["zh"], key)
            self.assertIn(key, app.STRINGS["en"], key)
            self.assertEqual(
                placeholders(app.STRINGS["zh"][key]),
                placeholders(app.STRINGS["en"][key]), key)

    def test_recovery_hints_say_what_to_do_next(self):
        # Every failure string is more than a bare error: it
        # carries a next step (and, where true, that nothing
        # was changed) in both languages.
        for key in RECOVERY_KEYS:
            for lang in ("zh", "en"):
                self.assertGreater(
                    len(app.STRINGS[lang][key]), 18,
                    (key, lang))
        self.assertIn("沒有被改動",
                      app.STRINGS["zh"]["import_failed"])
        self.assertIn("not changed",
                      app.STRINGS["en"]["import_failed"])
        self.assertIn("重新開啟",
                      app.STRINGS["zh"]["load_missing"])

    def test_no_bare_error_notices_left(self):
        self.assertNotIn(
            '_show_notice(self._t("title"), str(error))', SRC)
        self.assertIn("def _write_export", SRC)


@unittest.skipUnless(os.environ.get("DISPLAY"),
                     "GUI tests need a display (Xvfb)")
class GuiV381Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.deck = cls.tmp / "deck.md"
        cls.deck.write_text(
            "\n".join(f"## Q{i}\nA{i}\n" for i in range(16)),
            encoding="utf-8")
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
        for attr in ("_quizlet_dialog", "_exam_dialog",
                     "_notice_dialog"):
            window = getattr(a, attr, None)
            if window is not None:
                try:
                    window.destroy()
                except Exception:
                    pass
                setattr(a, attr, None)
        stats_window = getattr(a, "_stats_page_window", None)
        if stats_window is not None:
            try:
                stats_window.destroy()
            except Exception:
                pass
            a._stats_page_window = None
        if a.language != "zh":
            a._on_language(0)
        if a.theme != "light":
            a._toggle_theme()
        a.geometry("1040x1000+0+0")
        a._mode_index = 0
        a.seg_mode.select(0, animate=False)
        a._load([self.deck])
        a._start_session("fade")
        self.pump(0.6)
        a._flush_pending_saves()

    def tearDown(self):
        a = self.app
        while a._close_top_sheet():
            pass
        a._flush_pending_saves()
        self.pump(0.2)

    def canvas_texts(self, canvas):
        texts = {}
        for item in canvas.find_all():
            if canvas.type(item) != "text":
                continue
            text = canvas.itemcget(item, "text")
            font_name = canvas.itemcget(item, "font")
            try:
                family = self.app.tk.call(
                    "font", "actual", font_name, "-family")
            except Exception:
                family = str(font_name)
            texts[text] = family
        return texts

    def test_summary_shows_scope_size(self):
        a = self.app
        a._refresh_summary()
        summary = a.lbl_summary.cget("text")
        self.assertIn(a._t("mode_all"), summary)
        self.assertIn("16 張", summary)
        # Only the Show-answer button reveals.
        self.assertFalse(a.session.revealed)

    def test_empty_mode_scope_explains_itself(self):
        a = self.app
        a._on_mode(app.MODES.index("mistakes"))
        self.pump(0.5)
        self.assertEqual(a.session.cards, [])
        self.assertEqual(a._toast_kind, "warning")
        self.assertIn(a._t("mistakes_empty"),
                      a.lbl_summary.cget("text"))
        a._on_mode(0)
        self.pump(0.5)
        self.assertEqual(len(a.session.cards), 16)

    def test_toast_kinds_reach_the_pill(self):
        a = self.app
        a._flash_summary("✓ 已匯入 2 張卡")
        self.pump(0.2)
        self.assertEqual(a._toast_kind, "success")
        self.assertTrue(a._toast.winfo_ismapped())
        a._flash_summary(a._t("save_failed"), kind="error")
        self.pump(0.2)
        self.assertEqual(a._toast_kind, "error")
        self.assertIn("儲存失敗", a.lbl_summary.cget("text"))
        a._flash_summary(a._t("scope_empty"), kind="warning")
        self.pump(0.2)
        self.assertEqual(a._toast_kind, "warning")

    def test_exam_sheet_validates_inline(self):
        a = self.app
        a._open_exam_dialog()
        self.pump(0.6)
        self.assertIsNotNone(a._exam_dialog)
        # Default count fits the scope; ranges are stated.
        self.assertEqual(a._exam_entries["exam_count"].get(),
                         "16")
        self.assertIn("16", a._exam_hint.cget("text"))
        self.assertEqual(a._exam_hint.cget("fg"),
                         app.COLORS["muted"])
        # Too many questions: sheet stays, hint turns red.
        entry = a._exam_entries["exam_count"]
        entry.delete(0, "end")
        entry.insert(0, "99")
        a._exam_start_btn.command()
        self.pump(0.3)
        self.assertIsNotNone(a._exam_dialog)
        self.assertIsNone(a.exam)
        self.assertEqual(a._exam_hint.cget("fg"),
                         app.COLORS["red"])
        self.assertIn("1–16", a._exam_hint.cget("text"))
        # Non-numeric minutes: same inline recovery.
        entry.delete(0, "end")
        entry.insert(0, "4")
        minutes = a._exam_entries["exam_minutes"]
        minutes.delete(0, "end")
        minutes.insert(0, "abc")
        a._exam_start_btn.command()
        self.pump(0.3)
        self.assertIsNotNone(a._exam_dialog)
        self.assertIsNone(a.exam)
        # Cancel is a real button now, like the test sheet.
        a._exam_cancel_btn.command()
        self.pump(0.3)
        self.assertIsNone(a._exam_dialog)
        self.assertIsNone(a.exam)

    def test_exam_countdown_quiet_then_urgent_and_report(self):
        a = self.app
        a._open_exam_dialog()
        self.pump(0.6)
        entry = a._exam_entries["exam_count"]
        entry.delete(0, "end")
        entry.insert(0, "16")
        a._exam_start_btn.command()
        self.pump(0.6)
        self.assertIsNone(a._exam_dialog)
        self.assertIsNotNone(a.exam)
        self.assertIn("剩", a.lbl_exam.cget("text"))
        self.assertEqual(str(a.lbl_exam.cget("foreground")),
                         app.COLORS["muted"])
        # Last minute: red.
        a._cancel_after(a._exam_after)
        a.exam._started -= a.exam.limit_seconds - 30
        a._exam_tick()
        self.pump(0.2)
        self.assertEqual(str(a.lbl_exam.cget("foreground")),
                         app.COLORS["red"])
        # Report: 16 missed, 12 listed + overflow line.
        a._finish_exam()
        self.pump(0.6)
        labels = []

        def walk(widget):
            try:
                labels.append(widget.cget("text"))
            except Exception:
                pass
            for child in widget.winfo_children():
                walk(child)
        for child in a.winfo_children():
            walk(child)
        report = "\n".join(str(t) for t in labels)
        self.assertIn(a._t("exam_missed_more", count=4), report)
        self.assertIn("錯題 16 張", report)

    def test_stats_page_polish(self):
        a = self.app
        a._open_stats_page()
        self.pump(0.8)
        canvas = a._stats_page_canvas
        a._draw_stats_page(canvas)
        self.pump(0.2)
        texts = self.canvas_texts(canvas)
        # No reviews yet: accuracy is an em dash (the ring's
        # 0% goal percent is a different, honest number).
        self.assertIn("—", texts)
        # Heatmap scale labels + CJK streak face.
        self.assertIn("少", texts)
        self.assertIn("多", texts)
        streak = [t for t in texts if t.endswith("天")]
        self.assertTrue(streak, texts)
        self.assertNotIn("Playfair", texts[streak[0]])
        a._stats_page_window.destroy()
        a._stats_page_window = None
        self.pump(0.2)

    def test_quizlet_confirm_disabled_at_zero(self):
        a = self.app
        a._open_quizlet_import()
        self.pump(0.6)
        self.assertEqual(a._quizlet_confirm_btn._state,
                         "disabled")
        self.assertEqual(a._quizlet_preview_label.cget("fg"),
                         app.COLORS["red"])
        a._quizlet_text_box.focus_force()
        self.pump(0.2)
        a._quizlet_text_box.insert(
            "1.0", "hello\tworld\nfoo\tbar\n")
        a._quizlet_text_box.event_generate(
            "<KeyRelease>", keysym="a", when="now")
        self.pump(0.4)
        self.assertEqual(a._quizlet_confirm_btn._state, "normal")
        self.assertIn("2", a._quizlet_confirm_btn._text)
        a._quizlet_text_box.delete("1.0", "end")
        a._quizlet_text_box.event_generate(
            "<KeyRelease>", keysym="a", when="now")
        self.pump(0.4)
        self.assertEqual(a._quizlet_confirm_btn._state,
                         "disabled")
        a._quizlet_dialog.destroy()
        a._quizlet_dialog = None
        self.pump(0.2)

    def test_import_success_and_failure_feedback(self):
        a = self.app
        good = self.tmp / "import.csv"
        good.write_text("unique-q1,unique-a1\nunique-q2,unique-a2\n",
                        encoding="utf-8")
        original = app.filedialog.askopenfilename
        # v3.10.25: CSV import previews first (v3.10.17) and
        # only lands on confirm — drive the confirm directly.
        original_confirm = a._confirm_sheet
        a._confirm_sheet = lambda _t, _b, on_confirm: on_confirm()
        try:
            app.filedialog.askopenfilename = (
                lambda **_kw: str(good))
            a._import_csv()
            self.pump(0.5)
            self.assertEqual(a._toast_kind, "success")
            self.assertIn("已匯入 2 張", a.lbl_summary.cget("text"))
            # Failure: a directory is not an importable file;
            # the notice explains how to recover.
            app.filedialog.askopenfilename = (
                lambda **_kw: str(self.tmp))
            a._import_csv()
            self.pump(0.5)
            self.assertEqual(a._notice_title, a._t("import_title"))
            self.assertIn("匯入失敗", a._notice_body)
            self.assertIn("沒有被改動", a._notice_body)
        finally:
            app.filedialog.askopenfilename = original
            a._confirm_sheet = original_confirm

    def test_load_missing_and_export_failure_hints(self):
        a = self.app
        missing = self.tmp / "gone.md"
        a._load([missing])
        self.pump(0.5)
        self.assertIn("找不到", a._notice_body)
        self.assertIn("gone.md", a._notice_body)
        self.assertIn("重新開啟", a._notice_body)
        # Writing an export onto a directory fails softly.
        ok = a._write_export("匯出", self.tmp, "x")
        self.pump(0.3)
        self.assertFalse(ok)
        self.assertIn("匯出失敗", a._notice_body)
        self.assertIn("可寫入的資料夾", a._notice_body)


if __name__ == "__main__":
    unittest.main()
