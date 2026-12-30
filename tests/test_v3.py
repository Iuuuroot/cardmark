"""v3.0.0: dashboard/daily stats, search, favourites, undo,
session summary, and in-app text-card creation."""

import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

import flashdrill
import flashdrill_app as app

TODAY = date(2026, 12, 25)


def cards_from(text):
    cards, issues = flashdrill.parse_text(text, "deck.md")
    assert not issues
    return cards


DECK = """Q: Capital of France?
A: Paris
Tags: geo europe

Q: 2 + 2 = ?
A: 4
Tags: math

Q: Water formula?
A: H2O
Tags: science
"""


class DailyStatsTests(unittest.TestCase):
    def test_record_and_streak(self):
        daily = {}
        flashdrill.record_review_day(daily, 3, TODAY)
        flashdrill.record_review_day(daily, 1, TODAY)
        flashdrill.record_review_day(daily, 4, TODAY - timedelta(days=1))
        flashdrill.record_review_day(daily, 2, TODAY - timedelta(days=2))
        self.assertEqual(daily[TODAY.isoformat()],
                         {"reviewed": 2, "correct": 1})
        self.assertEqual(flashdrill.study_streak_days(daily, TODAY), 3)

    def test_streak_alive_before_today_review(self):
        daily = {}
        flashdrill.record_review_day(daily, 3, TODAY - timedelta(days=1))
        flashdrill.record_review_day(daily, 3, TODAY - timedelta(days=2))
        self.assertEqual(flashdrill.study_streak_days(daily, TODAY), 2)
        gap = {}
        flashdrill.record_review_day(gap, 3, TODAY - timedelta(days=3))
        self.assertEqual(flashdrill.study_streak_days(gap, TODAY), 0)

    def test_last_seven_days(self):
        daily = {}
        flashdrill.record_review_day(daily, 3, TODAY)
        week = flashdrill.last_n_days(daily, 7, TODAY)
        self.assertEqual(len(week), 7)
        self.assertTrue(week[-1]["is_today"])
        self.assertEqual(week[-1]["reviewed"], 1)
        self.assertEqual(week[0]["date"],
                         (TODAY - timedelta(days=6)).isoformat())

    def test_v2_file_loads_and_daily_preserved_on_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_text(json.dumps(
                {"version": 2, "cards": {"abc": {"right": 2}}}),
                encoding="utf-8")
            self.assertEqual(flashdrill.load_stats(path)["abc"]["right"], 2)
            self.assertEqual(flashdrill.load_daily(path), {})
            daily = {}
            flashdrill.record_review_day(daily, 3, TODAY)
            flashdrill.save_stats({"abc": {"right": 3}}, path, daily=daily)
            # A legacy caller saving without daily must not erase it.
            flashdrill.save_stats({"abc": {"right": 4}}, path)
            self.assertEqual(flashdrill.load_daily(path), daily)
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["version"], 3)

    def test_dashboard_stats(self):
        cards = cards_from(DECK)
        stats = {}
        flashdrill.set_favorite(stats, cards[0], True)
        daily = {}
        flashdrill.record_review_day(daily, 3, TODAY)
        data = flashdrill.dashboard_stats(cards, stats, daily, TODAY)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["due"], 3)
        self.assertEqual(data["favorites"], 1)
        self.assertEqual(data["today_reviewed"], 1)
        self.assertEqual(data["streak_days"], 1)
        self.assertEqual(len(data["week"]), 7)


class SearchAndFavoriteTests(unittest.TestCase):
    def test_search_question_answer_tag(self):
        cards = cards_from(DECK)
        self.assertEqual(
            [c.answer for c in flashdrill.search_cards(cards, "paris")],
            ["Paris"])
        self.assertEqual(len(flashdrill.search_cards(cards, "#math")), 1)
        self.assertEqual(len(flashdrill.search_cards(cards, "capital geo")), 1)
        self.assertEqual(flashdrill.search_cards(cards, "zzz"), [])
        self.assertEqual(len(flashdrill.search_cards(cards, "")), 3)

    def test_favorite_persistence_and_filter(self):
        cards = cards_from(DECK)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            stats = {}
            self.assertTrue(flashdrill.set_favorite(stats, cards[1], True))
            flashdrill.save_stats(stats, path)
            loaded = flashdrill.load_stats(path, cards)
            self.assertTrue(flashdrill.is_favorite(loaded, cards[1]))
            only = flashdrill.filter_cards(cards, loaded,
                                           favorites_only=True)
            self.assertEqual([c.id for c in only], [cards[1].id])
            flashdrill.set_favorite(loaded, cards[1], False)
            self.assertFalse(flashdrill.is_favorite(loaded, cards[1]))


class UndoAndSummaryTests(unittest.TestCase):
    def make_session(self):
        cards = cards_from(DECK)
        stats, daily = {}, {}
        session = app.SessionController(cards, stats, daily=daily)
        return cards, stats, daily, session

    def test_undo_restores_stats_daily_and_position(self):
        cards, stats, daily, session = self.make_session()
        session.reveal()
        session.grade(1)
        self.assertEqual(session.index, 1)
        self.assertEqual(stats[cards[0].id]["wrong"], 1)
        card = session.undo()
        self.assertEqual(card.id, cards[0].id)
        self.assertEqual(session.index, 0)
        self.assertTrue(session.revealed)
        self.assertNotIn(cards[0].id, stats)
        self.assertEqual(daily, {})
        self.assertEqual(session.reviewed, 0)
        self.assertFalse(session.can_undo)
        self.assertIsNone(session.undo())

    def test_undo_restores_previous_record(self):
        cards, stats, daily, session = self.make_session()
        session.reveal(); session.grade(3)
        before = dict(stats[cards[0].id])
        session.reveal(); session.grade(1)
        session.undo()
        self.assertEqual(session.index, 1)
        self.assertEqual(stats[cards[0].id], before)
        self.assertEqual(session.grade_counts, {1: 0, 2: 0, 3: 1, 4: 0})

    def test_summary_grade_distribution_and_missed(self):
        cards, stats, daily, session = self.make_session()
        for grade in (1, 3, 4):
            session.reveal()
            session.grade(grade)
        summary = session.summary()
        self.assertEqual(summary["grade_counts"],
                         {1: 1, 2: 0, 3: 1, 4: 1})
        self.assertEqual([c.id for c in summary["missed_cards"]],
                         [cards[0].id])
        self.assertAlmostEqual(summary["accuracy"], 2 / 3)
        self.assertTrue(summary["finished"])


class TextCardTests(unittest.TestCase):
    def test_format_text_card(self):
        block = flashdrill.format_text_card(
            "光合作用的產物？", "葡萄糖和氧氣", ["bio"])
        cards, issues = flashdrill.parse_text(block, "x.md")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].answer, "葡萄糖和氧氣")
        self.assertEqual(cards[0].tags, ["bio"])
        with self.assertRaises(ValueError):
            flashdrill.format_text_card("", "a")
        with self.assertRaises(ValueError):
            flashdrill.format_text_card("q", " ")

    def test_add_text_card_to_open_deck(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.md"
            deck.write_text(DECK, encoding="utf-8")
            state = app.AppState(stats_file=Path(tmp) / "stats.json")
            state.load_paths([deck])
            target, card = state.add_text_card("新題目", "新答案", ["new"])
            self.assertEqual(target, deck)
            self.assertEqual(card.question, "新題目")
            self.assertEqual(len(state.cards), 4)
            self.assertIn("Q: 新題目", deck.read_text(encoding="utf-8"))

    def test_add_text_card_without_deck_uses_my_cards(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"FLASHDRILL_HOME": tmp}
            with mock.patch.dict(os.environ, env):
                state = app.AppState(stats_file=Path(tmp) / "stats.json")
                target, card = state.add_text_card("Q1", "A1")
            self.assertEqual(target.name, "my-cards.md")
            self.assertTrue(target.exists())
            self.assertEqual(card.answer, "A1")


class AppStateV3Tests(unittest.TestCase):
    def test_modes_dashboard_search_favorite(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.md"
            deck.write_text(DECK, encoding="utf-8")
            state = app.AppState(stats_file=Path(tmp) / "stats.json")
            state.load_paths([deck])
            self.assertIn("favorites", app.MODES)
            self.assertEqual(state.select("favorites"), [])
            state.toggle_favorite(state.cards[0])
            self.assertEqual(len(state.select("favorites")), 1)
            self.assertEqual(len(state.search("paris")), 1)
            data = state.dashboard()
            self.assertEqual(data["total"], 3)
            self.assertEqual(data["favorites"], 1)
            # Favourite survives a reload from disk.
            state2 = app.AppState(stats_file=Path(tmp) / "stats.json")
            state2.load_paths([deck])
            self.assertTrue(state2.is_favorite(state2.cards[0]))

    def test_session_records_daily(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.md"
            deck.write_text(DECK, encoding="utf-8")
            state = app.AppState(stats_file=Path(tmp) / "stats.json")
            state.load_paths([deck])
            session = state.start_session()
            session.reveal()
            session.grade(3)
            today = date.today().isoformat()
            self.assertEqual(state.daily[today]["reviewed"], 1)
            saved = flashdrill.load_daily(Path(tmp) / "stats.json")
            self.assertEqual(saved[today]["correct"], 1)

    def test_v3_strings_and_icons(self):
        self.assertEqual(set(app.STRINGS["zh"]), set(app.STRINGS["en"]))
        for key in ("search", "new_card", "favorite", "undo",
                    "mode_favorites", "summary_again"):
            self.assertIn(key, app.CONTROL_ICONS)
            self.assertIn(app.CONTROL_ICONS[key], app.ICONS)
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
