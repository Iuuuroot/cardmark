"""v3.6.0: final polish — README mode overview, regression sweep
(corrupt stats/daily heals), mobile perf + confirm sheet, version
consistency across every surface."""
import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def table_blocks(text):
    """Contiguous runs of markdown table rows."""
    blocks, current = [], []
    for line in text.splitlines():
        if line.startswith("|"):
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


class ReadmeTests(unittest.TestCase):
    """README: bilingual mode overview, tables never broken."""

    @classmethod
    def setUpClass(cls):
        cls.readme = read("README.md")
        cls.en, cls.zh = cls.readme.split("## 繁體中文版", 1)

    def test_no_blank_line_inside_tables(self):
        # Regression guard for the old table breakage: a blank
        # line between table rows ends the table on GitHub.
        lines = self.readme.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("|") and i + 2 < len(lines):
                self.assertFalse(
                    lines[i + 1].strip() == ""
                    and lines[i + 2].startswith("|"),
                    f"blank line inside table at line {i + 2}")

    def test_tables_well_formed(self):
        for block in table_blocks(self.readme):
            widths = {row.replace("\\|", "").count("|")
                      for row in block}
            self.assertEqual(len(widths), 1, block[0])

    def test_bilingual_table_row_parity(self):
        en_rows = sum(1 for line in self.en.splitlines()
                      if line.startswith("|"))
        zh_rows = sum(1 for line in self.zh.splitlines()
                      if line.startswith("|"))
        self.assertEqual(en_rows, zh_rows)

    def test_mode_overview_both_languages(self):
        self.assertIn("## Study Modes", self.en)
        self.assertIn("學習模式總覽", self.zh)
        # v3.10.400: only the four modes remain in the app;
        # Write/Spell/Test/Blocks were deleted from the UI.
        for token in ("Learn", "Match", "Multiple choice",
                      "Timed exam"):
            self.assertIn(token, self.en)
        for token in ("Learn", "Match", "選擇題", "計時考試"):
            self.assertIn(token, self.zh)
        for token in ("Starred-only", "Folders", "Mastery",
                      "Quizlet-format import", "Offline"):
            self.assertIn(token, self.en)
        for token in ("收藏專練", "資料夾", "掌握度",
                      "匯入 Quizlet 格式", "離線"):
            self.assertIn(token, self.zh)

    def test_feature_tables_cover_new_modes(self):
        for token in ("Adaptive Learn", "Match game",
                      "Multiple choice (v3.4)", "Timed exam (v3.4)",
                      "Starred-only practice", "Folders (v3.5.8)",
                      "Mastery overview", "Quizlet-format import",
                      "Offline / PWA"):
            self.assertIn(token, self.en, token)
        for token in ("適應性學習 Learn", "配對遊戲 Match",
                      "選擇題模式（v3.4）", "計時考試（v3.4）",
                      "收藏專練（v3.5.9）", "資料夾（v3.5.8）",
                      "掌握度總覽（v3.5.8）", "匯入 Quizlet 格式",
                      "離線／PWA"):
            self.assertIn(token, self.zh, token)

    def test_reveal_rule_stated_and_no_tap_flip(self):
        self.assertIn("tapping the card itself does nothing",
                      self.en)
        self.assertIn("點卡片本體", self.zh)
        self.assertNotIn("點按／滑動翻卡", self.readme)
        self.assertNotIn("tap-to-flip", self.readme.lower()
                         .replace("tap-to-flip and its wobble "
                                  "reverted", ""))


class CorruptDataTests(unittest.TestCase):
    """Boundary regressions fixed in v3.6.0 (each failed before)."""

    def setUp(self):
        self.cards = [Card(f"q{i}", f"a{i}") for i in range(6)]
        self.junk = {
            self.cards[0].id: {"right": "x", "wrong": None,
                               "reps": "y", "ease": float("nan"),
                               "interval": float("inf"),
                               "due": "not-a-date",
                               "favorite": "yes"},
            self.cards[1].id: {"right": -5, "wrong": -3,
                               "interval": 10 ** 12, "ease": 1e9},
            self.cards[2].id: [],
            self.cards[3].id: 42,
            self.cards[4].id: None,
        }
        self.daily = {"2026-12-27": {"reviewed": "x",
                                     "correct": None},
                      "2026-12-26": {"reviewed": 3, "correct": 2},
                      "junk": 5}

    def test_aggregates_never_crash(self):
        dash = flashdrill.dashboard_stats(
            self.cards, self.junk, self.daily, TODAY)
        self.assertEqual(dash["today_reviewed"], 0)
        self.assertEqual(dash["streak_days"], 1)
        self.assertIn("Favourites:",
                      flashdrill.stats_report(self.cards,
                                              self.junk, TODAY,
                                              self.daily))
        page = flashdrill.statistics_page_data(
            self.cards, self.junk, self.daily, today=TODAY)
        self.assertEqual(page["total_reviewed"], 3)
        summary = flashdrill.mastery_summary(self.cards, self.junk)
        self.assertEqual(summary["total"], 6)
        self.assertEqual(
            len(flashdrill.learn_queue(self.cards, self.junk)), 6)
        self.assertTrue(flashdrill.typed_queue(
            self.cards, self.junk, mode="write"))
        self.assertEqual(
            len(flashdrill.sort_cards(self.cards, self.junk,
                                      sort="due")), 6)
        self.assertEqual(
            len(flashdrill.deck_summaries(self.cards, self.junk)),
            1)
        self.assertEqual(flashdrill.mastery_bucket(42), "unseen")
        self.assertIsNone(flashdrill.card_accuracy("junk"))

    def test_sm2_heals_and_clamps(self):
        rec = {"right": None, "wrong": "x", "reps": 9,
               "ease": float("nan"), "interval": 10 ** 12}
        out = flashdrill.sm2_update(rec, 3, TODAY)
        self.assertEqual(out["right"], 1)
        self.assertLessEqual(out["interval"], 36500)
        self.assertGreaterEqual(out["ease"], 1.3)
        self.assertLessEqual(out["ease"], 10.0)
        # v3.7.6: a junk grade raises instead of silently
        # becoming Good, and leaves the record untouched.
        for junk in (99, "junk"):
            rec = {}
            with self.assertRaises(ValueError, msg=repr(junk)):
                flashdrill.sm2_update(rec, junk, TODAY)
            self.assertEqual(rec, {})

    def test_load_boundaries_heal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_text(json.dumps({
                "version": 3,
                "cards": {"a": 42,
                          "b": {"right": "3", "wrong": -1,
                                "ease": "junk", "extra": "kept"}},
                "daily": {"2026-12-27": {"reviewed": "x",
                                         "correct": 2},
                          "bad": {"reviewed": 1}}}),
                encoding="utf-8")
            stats = flashdrill.load_stats(path)
            self.assertNotIn("a", stats)
            self.assertEqual(stats["b"]["right"], 3)
            self.assertEqual(stats["b"]["wrong"], 0)
            self.assertEqual(stats["b"]["extra"], "kept")
            daily = flashdrill.load_daily(path)
            # v3.10.463: correct clamps to reviewed.
            self.assertEqual(daily, {"2026-12-27": {
                "reviewed": 0, "correct": 0}})

    def test_daily_helpers_heal(self):
        daily = {"2026-12-27": "junk"}
        entry = flashdrill.record_review_day(daily, 3, TODAY)
        self.assertEqual(entry, {"reviewed": 1, "correct": 1})
        self.assertEqual(
            flashdrill.study_streak_days(self.daily, TODAY), 1)
        week = flashdrill.last_n_days(self.daily, 7, TODAY)
        self.assertEqual(week[-1]["reviewed"], 0)
        self.assertEqual(flashdrill.last_n_days({}, -3), [])
        goal = flashdrill.daily_goal_progress(self.daily, 20, TODAY)
        self.assertEqual(goal["today"], 0)

    def test_backup_merge_heals(self):
        backup = {"stats": {"x": {"right": "5", "wrong": None,
                                  "favorite": True},
                            "y": 42},
                  "daily": {"2026-12-27": {"reviewed": "7",
                                           "correct": "x"}}}
        stats, daily, _ = flashdrill.merge_backup(
            {"x": "junk"}, {"2026-12-27": "junk"}, backup)
        self.assertEqual(stats["x"]["right"], 5)
        self.assertNotIn("y", stats)
        self.assertEqual(daily["2026-12-27"]["reviewed"], 7)
        stats2, daily2, _ = flashdrill.merge_backup(
            {}, {}, backup, mode="overwrite")
        self.assertEqual(daily2["2026-12-27"]["correct"], 0)

    def test_set_favorite_heals_junk_record(self):
        stats = {self.cards[0].id: 42}
        self.assertTrue(flashdrill.set_favorite(
            stats, self.cards[0], True))
        self.assertTrue(flashdrill.is_favorite(
            stats, self.cards[0]))

    def test_progress_bar_never_overflows(self):
        for done, total in [(5, 3), (-1, 10), (3, -1), (0, 0)]:
            bar = flashdrill.progress_bar(done, total)
            self.assertEqual(bar.count("█") + bar.count("░"), 20)

    def test_appstate_statistics_junk(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = app.AppState(
                stats_file=Path(tmp) / "stats.json")
            state.cards = self.cards
            state.stats = self.junk
            state.daily = self.daily
            self.assertEqual(state.statistics()["right"], 0)
            self.assertEqual(state.dashboard()["total"], 6)


class MobilePolishTests(unittest.TestCase):
    def test_no_native_confirm_or_select(self):
        js = read("mobile", "app.js")
        self.assertNotIn("confirm(", js.replace(
            "askConfirm(", "").replace("closeConfirm(", ""))
        self.assertNotIn("alert(", js)
        self.assertNotIn("<select", read("mobile", "index.html"))
        html = read("mobile", "index.html")
        for token in ('id="confirm-sheet"', 'id="confirm-ok"',
                      'id="confirm-cancel"', 'id="confirm-text"',
                      "alertdialog"):
            self.assertIn(token, html)
        for token in ("askConfirm", "closeConfirm",
                      "deleteAction", "刪除", "Delete"):
            self.assertIn(token, js)
        css = read("mobile", "style.css")
        block = css.split("v3.6.0: in-app delete-confirm", 1)[1]
        for token in ("backdrop-filter:var(--glass-blur)",
                      "border-radius:28px", "var(--red)",
                      "prefers-reduced-motion", "var(--spring"):
            self.assertIn(token, block)

    def test_perf_hot_spots(self):
        js = read("mobile", "app.js")
        # save(): one serialization via serializeState (v3.8.5
        # dedupes the cards alias), unchanged writes skipped.
        self.assertEqual(js.count("JSON.stringify(state)"), 0)
        self.assertIn("function serializeState(", js)
        self.assertIn("lastSavedJson", js)
        self.assertIn("json !== lastSavedJson", js)
        # dashboard(): single pass (v3.10.384: the pass lives
        # in aggregateCounts, shared with scope counts).
        dash = js.split("function dashboard(", 1)[1] \
                 .split("function practiceCards", 1)[0]
        self.assertEqual(dash.count("cardId(c)"), 0)
        self.assertIn("aggregateCounts(state.cards", dash)
        # Static node lists cached, not re-queried per render.
        for token in ("I18N_NODES", "SCOPE_NODES", "GRADE_NODES"):
            self.assertIn(token, js)
        # End the slice at grade's opening paren, not its full
        # signature: grade gained an opts parameter in v3.7.9
        # (grade(g, opts)), and splitting on "function grade(g)"
        # silently sliced to end-of-file, flagging the one-time
        # boot wiring instead of the render hot path.
        render = js.split("function render(", 1)[1] \
                   .split("function grade(", 1)[0]
        self.assertNotIn('querySelectorAll("[data-i18n]")', render)
        self.assertNotIn('querySelectorAll(".grade")', render)

    def test_mobile_clean_helpers_wired(self):
        js = read("mobile", "app.js")
        for token in ("function cleanStats", "function cleanDaily",
                      "function safeNum",
                      "state.stats = cleanStats(src.stats)",
                      "state.daily = cleanDaily(src.daily)"):
            self.assertIn(token, js)


class VersionTests(unittest.TestCase):
    def test_version_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertRegex(app.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        package = json.loads(read("package.json"))
        self.assertEqual(package["version"], _V)
        self.assertIn(f'const CACHE = "cardmark-v{_V}"',
                      read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        changelog = read("CHANGELOG.md")
        self.assertIn("## [3.6.1]", changelog)
        self.assertIn("大更新", changelog)
        self.assertIn("模式總覽", changelog)
        # History is preserved below the new entry.
        self.assertLess(changelog.index("## [3.6.1]"),
                        changelog.index("## [3.5.9]"))
        for workflow in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", workflow)
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed

    def test_license_untouched_shape(self):
        license_text = read("LICENSE")
        self.assertIn("MIT License", license_text)
        self.assertIn("Iuuuroot", license_text)


if __name__ == "__main__":
    unittest.main()
