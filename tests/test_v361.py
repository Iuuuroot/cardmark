"""v3.6.1: mistake book + achievement badges + boundary sweep.

Covers the new core logic (recent_results tracking, mistake-book
membership/order/graduation, legacy inference, badges), the bug
fixes (bounded edit distance, duplicate totals, junk backup
version/daily keys, heatmap cap) and both UIs' wiring (scope,
one-tap entries, badge panels, bilingual strings, versions).
"""
import json
import time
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


def grade(stats, card, *grades, today=TODAY):
    rec = stats.setdefault(card.id, {})
    for g in grades:
        flashdrill.sm2_update(rec, g, today=today)
    return rec


class MistakeBookCoreTests(unittest.TestCase):
    def setUp(self):
        self.cards = [Card(f"題目{i}", f"answer{i}")
                      for i in range(6)]
        self.stats = {}

    def book(self):
        return [c.question for c in flashdrill.mistake_cards(
            self.cards, self.stats)]

    def test_wrong_collects_weakest_first(self):
        grade(self.stats, self.cards[0], 1)
        grade(self.stats, self.cards[1], 1, 1)
        grade(self.stats, self.cards[2], 3)
        self.assertEqual(self.book(), ["題目1", "題目0"])
        summary = flashdrill.mistake_summary(self.cards, self.stats)
        self.assertEqual(summary["mistakes"], 2)
        self.assertEqual(summary["total"], 6)
        self.assertAlmostEqual(summary["fraction"], 2 / 6)

    def test_one_correct_demotes_two_graduate(self):
        grade(self.stats, self.cards[0], 1)
        grade(self.stats, self.cards[1], 1)
        grade(self.stats, self.cards[0], 3)  # demoted, still in
        self.assertEqual(self.book(), ["題目1", "題目0"])
        grade(self.stats, self.cards[0], 3)  # graduated out
        self.assertEqual(self.book(), ["題目1"])

    def test_wrong_again_after_graduation_reenters(self):
        grade(self.stats, self.cards[0], 1, 3, 3)
        self.assertEqual(self.book(), [])
        grade(self.stats, self.cards[0], 1)
        self.assertEqual(self.book(), ["題目0"])

    def test_recent_results_recorded_and_capped(self):
        rec = grade(self.stats, self.cards[0],
                    *([1, 3] * 8))
        self.assertEqual(len(rec["recent_results"]),
                         flashdrill.RECENT_RESULTS_MAX)
        self.assertEqual(rec["recent_results"][-2:], [0, 1])
        self.assertEqual(rec["last_wrong"], TODAY.isoformat())

    def test_legacy_records_without_recent_results(self):
        legacy = {
            # wrong more than right: in the book
            self.cards[0].id: {"right": 1, "wrong": 3, "reps": 0},
            # mostly right, reps alive: out
            self.cards[1].id: {"right": 9, "wrong": 1, "reps": 4},
            # reps reset by a last Again: in, even if right > wrong
            self.cards[2].id: {"right": 5, "wrong": 2, "reps": 0},
            # never wrong: out
            self.cards[3].id: {"right": 4, "wrong": 0, "reps": 3},
        }
        got = [c.question for c in flashdrill.mistake_cards(
            self.cards, legacy)]
        self.assertEqual(sorted(got), ["題目0", "題目2"])

    def test_fresh_miss_outranks_legacy(self):
        self.stats[self.cards[0].id] = {
            "right": 0, "wrong": 9, "reps": 0}
        grade(self.stats, self.cards[1], 1)
        self.assertEqual(self.book()[0], "題目1")

    def test_empty_junk_and_duplicates(self):
        self.assertEqual(flashdrill.mistake_cards([], {}), [])
        self.assertEqual(
            flashdrill.mistake_summary([], {}),
            {"total": 0, "mistakes": 0, "fraction": 0.0})
        junk = {self.cards[0].id: None,
                self.cards[1].id: "x",
                self.cards[2].id: {"recent_results": "junk",
                                   "wrong": "x"}}
        self.assertEqual(
            flashdrill.mistake_cards(self.cards, junk), [])
        grade(self.stats, self.cards[0], 1)
        dup = self.cards + [self.cards[0], self.cards[0]]
        self.assertEqual(
            len(flashdrill.mistake_cards(dup, self.stats)), 1)
        self.assertEqual(
            flashdrill.mistake_summary(dup, self.stats)["total"], 6)

    def test_scope_and_filter(self):
        grade(self.stats, self.cards[3], 1)
        grade(self.stats, self.cards[1], 1, 1)
        scope = flashdrill.practice_scope_cards(
            self.cards, self.stats, "mistakes")
        self.assertEqual([c.question for c in scope],
                         ["題目1", "題目3"])  # weakest first
        filtered = flashdrill.filter_cards(
            self.cards, self.stats, mistakes_only=True)
        self.assertEqual(sorted(c.question for c in filtered),
                         ["題目1", "題目3"])
        self.assertIn("mistakes", flashdrill.PRACTICE_SCOPES)
        # Empty book stays empty, never the whole deck.
        self.assertEqual(flashdrill.practice_scope_cards(
            self.cards, {}, "mistakes"), [])

    def test_clean_record_heals_recent_results(self):
        healed = flashdrill._clean_record(
            {"recent_results": [1, 0, "x", None, True] * 6,
             "last_wrong": 20261227})
        self.assertLessEqual(len(healed["recent_results"]),
                             flashdrill.RECENT_RESULTS_MAX)
        self.assertTrue(all(v in (0, 1)
                            for v in healed["recent_results"]))
        self.assertEqual(healed["last_wrong"], "20261227")
        junk = flashdrill._clean_record({"recent_results": "nope"})
        self.assertNotIn("recent_results", junk)

    def test_backup_roundtrip_keeps_book(self):
        grade(self.stats, self.cards[0], 1)
        for card in self.cards:
            rec = self.stats.get(card.id)
            if rec is not None:
                rec["question"], rec["answer"] = \
                    card.question, card.answer
        backup = flashdrill.make_backup(self.stats, {},
                                        cards=self.cards)
        parsed = flashdrill.parse_backup(
            json.dumps(backup, ensure_ascii=False))
        stats, _daily, _settings = flashdrill.merge_backup(
            {}, {}, parsed, mode="overwrite")
        self.assertEqual(
            [c.question for c in flashdrill.mistake_cards(
                self.cards, stats)], ["題目0"])


class BadgeCoreTests(unittest.TestCase):
    def setUp(self):
        self.cards = [Card(f"q{i}", f"a{i}") for i in range(4)]

    def badges(self, stats=None, daily=None, match=None):
        return {b["id"]: b for b in flashdrill.achievement_badges(
            self.cards, stats or {}, daily or {},
            match_best_seconds=match, today=TODAY)}

    def test_twelve_badges_shape(self):
        badges = flashdrill.achievement_badges(
            self.cards, {}, {}, today=TODAY)
        self.assertEqual(len(badges), 12)
        for badge in badges:
            self.assertEqual(
                set(badge), {"id", "icon", "kind", "target",
                             "current", "unlocked", "progress"})
            self.assertFalse(badge["unlocked"])
            self.assertEqual(badge["progress"], 0.0)
        summary = flashdrill.achievement_summary(badges)
        self.assertEqual(summary, {"total": 12, "unlocked": 0,
                                   "fraction": 0.0})

    def test_answers_from_daily_or_cards(self):
        daily = {"2026-12-27": {"reviewed": 120, "correct": 90}}
        badges = self.badges(daily=daily)
        self.assertTrue(badges["first_steps"]["unlocked"])
        self.assertTrue(badges["answers_100"]["unlocked"])
        self.assertFalse(badges["answers_500"]["unlocked"])
        self.assertAlmostEqual(
            badges["answers_500"]["progress"], 120 / 500)
        stats = {self.cards[0].id: {"right": 600, "wrong": 0}}
        badges = self.badges(stats=stats)
        self.assertEqual(badges["answers_500"]["current"], 600)
        self.assertTrue(badges["answers_500"]["unlocked"])

    def test_streak_badge_uses_longest_never_relocks(self):
        daily = {f"2026-12-{day:02d}": {"reviewed": 5, "correct": 5}
                 for day in range(18, 25)}  # 7 days, ended 12-24
        self.assertEqual(flashdrill.longest_streak_days(daily), 7)
        badges = self.badges(daily=daily)
        self.assertTrue(badges["streak_3"]["unlocked"])
        self.assertTrue(badges["streak_7"]["unlocked"])
        self.assertFalse(badges["streak_30"]["unlocked"])
        junk = {"bad": {"reviewed": 9}, "2026-12-27": "x",
                "2026-12-26": {"reviewed": "x"}}
        self.assertEqual(flashdrill.longest_streak_days(junk), 0)
        self.assertEqual(flashdrill.longest_streak_days({}), 0)

    def test_mastered_and_match_badges(self):
        stats = {c.id: {"right": 9, "wrong": 1, "reps": 4}
                 for c in self.cards}
        badges = self.badges(stats=stats, match=42.5)
        self.assertEqual(badges["mastered_10"]["current"], 4)
        self.assertFalse(badges["mastered_10"]["unlocked"])
        self.assertTrue(badges["match_60"]["unlocked"])
        self.assertFalse(badges["match_30"]["unlocked"])
        self.assertAlmostEqual(badges["match_30"]["progress"],
                               30 / 42.5)
        badges = self.badges(match="junk")
        self.assertEqual(badges["match_60"]["current"], 0)
        self.assertFalse(badges["match_60"]["unlocked"])

    def test_duplicate_cards_count_once(self):
        stats = {self.cards[0].id: {"right": 9, "wrong": 1,
                                    "reps": 4}}
        badges = flashdrill.achievement_badges(
            [self.cards[0]] * 10, stats, {}, today=TODAY)
        by_id = {b["id"]: b for b in badges}
        self.assertEqual(by_id["mastered_10"]["current"], 1)
        self.assertEqual(by_id["answers_100"]["current"], 10)


class BoundaryFixTests(unittest.TestCase):
    def test_huge_paste_check_is_fast(self):
        start = time.time()
        result = flashdrill.check_typed_answer(
            "x" * 100000, "y" * 100)
        elapsed = time.time() - start
        self.assertEqual(result["result"], "wrong")
        self.assertLess(elapsed, 1.0)  # was ~8.6s before v3.6.1
        start = time.time()
        result = flashdrill.check_typed_answer(
            "x" * 20000, "y" * 20000)
        self.assertEqual(result["result"], "wrong")
        self.assertLess(time.time() - start, 1.0)

    def test_bounded_edit_distance_semantics(self):
        ed = flashdrill.edit_distance
        self.assertEqual(ed("kitten", "sitting"), 3)
        self.assertEqual(ed("kitten", "sitting", limit=3), 3)
        self.assertEqual(ed("kitten", "sitting", limit=2), 3)
        self.assertEqual(ed("appel", "apple", limit=1), 1)
        self.assertEqual(ed("", "abc", limit=2), 3)
        self.assertEqual(ed("abc", "abc", limit=0), 0)
        # Near-miss detection unchanged for realistic lengths.
        near = flashdrill.check_typed_answer("appel", "apple")
        self.assertEqual(near["result"], "near")
        self.assertEqual(near["distance"], 1)

    def test_duplicate_cards_no_double_totals(self):
        card = Card("q", "a")
        stats = {card.id: {"right": 3, "wrong": 1, "interval": 30,
                           "last_reviewed": "2026-12-01"}}
        dash = flashdrill.dashboard_stats([card, card, card], stats)
        self.assertEqual(dash["total"], 1)
        self.assertEqual((dash["right"], dash["wrong"]), (3, 1))
        page = flashdrill.statistics_page_data(
            [card, card], stats, {}, today=TODAY)
        self.assertEqual(page["total_cards"], 1)
        self.assertEqual(page["right"], 3)
        report = flashdrill.stats_report([card, card], stats)
        self.assertIn("Cards:          1", report)
        self.assertIn("Total answers:  4", report)

    def test_junk_backup_version_is_value_error(self):
        for junk in ([1], None, "x", {"v": 1}):
            with self.assertRaises(ValueError):
                flashdrill.parse_backup(
                    {"kind": flashdrill.BACKUP_KIND,
                     "backup_version": junk, "stats": {}})
        with self.assertRaises(ValueError):
            flashdrill.parse_backup(
                {"kind": flashdrill.BACKUP_KIND,
                 "backup_version": 99, "stats": {}})

    def test_merge_backup_drops_junk_daily_keys(self):
        backup = {"stats": {}, "settings": {}, "daily": {
            "bad": {"reviewed": 9, "correct": 9},
            "2026-13-40": {"reviewed": 9, "correct": 9},
            "2026-12-27": {"reviewed": 2, "correct": 1}}}
        _s, daily, _set = flashdrill.merge_backup(
            {}, {"junk": {"reviewed": 5}}, backup)
        self.assertEqual(list(daily), ["2026-12-27"])
        _s, daily, _set = flashdrill.merge_backup(
            {}, {}, backup, mode="overwrite")
        self.assertEqual(list(daily), ["2026-12-27"])

    def test_heatmap_weeks_capped(self):
        self.assertEqual(
            len(flashdrill.heatmap_data({}, weeks=100000)), 53 * 7)
        self.assertEqual(
            len(flashdrill.heatmap_data({}, weeks=12)), 84)


class DesktopWiringTests(unittest.TestCase):
    def test_modes_and_strings(self):
        self.assertIn("mistakes", app.MODES)
        self.assertEqual(app.CONTROL_ICONS["mode_mistakes"], "missed")
        for lang in ("zh", "en"):
            for key in ("mode_mistakes", "mistakes_practice",
                        "mistakes_empty", "mistakes_started",
                        "badges_title", "badges_count",
                        "badge_match_none"):
                self.assertIn(key, app.STRINGS[lang], (lang, key))
            for badge_id, _icon, _kind, _t in \
                    flashdrill.ACHIEVEMENT_BADGES:
                self.assertIn(f"badge_{badge_id}",
                              app.STRINGS[lang], (lang, badge_id))

    def test_app_state_mistakes_and_tag(self):
        state = app.AppState.__new__(app.AppState)
        state.cards = [Card("q1", "a1", tags=["x"]),
                       Card("q2", "a2", tags=["y"]),
                       Card("q3", "a3", tags=["x"])]
        state.stats = {}
        state.daily = {}
        grade(state.stats, state.cards[0], 1)
        grade(state.stats, state.cards[1], 1, 1)
        self.assertEqual(
            [c.question for c in state.select("mistakes")],
            ["q2", "q1"])  # weakest first
        self.assertEqual(
            [c.question for c in state.select("mistakes", tag="x")],
            ["q1"])
        self.assertEqual(state.mistake_summary()["mistakes"], 2)
        badges = state.achievement_badges(match_best_seconds=25)
        self.assertEqual(len(badges), 12)
        self.assertTrue({b["id"]: b for b in badges}
                        ["match_30"]["unlocked"])

    def test_source_wiring(self):
        src = read("flashdrill_app.py")
        for token in ("btn_mistakes", "_start_mistakes",
                      "_match_best_seconds", "achievement_badges",
                      "badges_title"):
            self.assertIn(token, src)
        # Starred entry respects the tag filter now.
        self.assertIn('practice_cards(\n            "favorites"',
                      src)


class MobileWiringTests(unittest.TestCase):
    def test_mobile_source(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        for token in ("mistakeCards", "mistakeSummary",
                      "achievementBadges", "renderBadges",
                      "mistakes-practice", "recent_results",
                      '"mistakes"'):
            self.assertIn(token, js)
        self.assertIn('data-mode="mistakes"', html)
        self.assertIn('id="mistakes-practice"', html)
        self.assertIn('id="badges-grid"', html)
        self.assertIn(".badge-cell", css)
        self.assertIn(".badges-grid", css)
        # Badge names exist in both languages.
        for badge_id, _i, _k, _t in flashdrill.ACHIEVEMENT_BADGES:
            self.assertEqual(
                js.count(f"badge_{badge_id}:"), 2, badge_id)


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
        self.assertIn("錯題本", changelog)
        self.assertIn("成就徽章", changelog)
        readme = read("README.md")
        self.assertIn("Mistake book (v3.6.1)", readme)
        self.assertIn("錯題本（v3.6.1）", readme)
        self.assertIn("Achievement badges (v3.6.1)", readme)
        self.assertIn("成就徽章（v3.6.1）", readme)
        for workflow in ("build-exe.yml", "build-apk.yml"):
            text = read(".github", "workflows", workflow)
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed


if __name__ == "__main__":
    unittest.main()
