"""v3.7.2: deck covers + today's picks + perf + regression sweep.

Core logic is pure (flashdrill.py mirrored by mobile/app.js);
desktop/mobile UI wiring is checked by source tokens the same
way earlier rounds did, plus AppState behaviour headlessly.
"""
import json
import random
import time
import unittest
from datetime import date
from pathlib import Path

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def cards(n, start=0):
    return [flashdrill.Card(f"q{i}", f"a{i}")
            for i in range(start, start + n)]


def seen(card, due="2026-12-20", right=2, wrong=0, **extra):
    rec = {"right": right, "wrong": wrong, "reps": 2, "due": due,
           "last_reviewed": "2026-12-20"}
    rec.update(extra)
    return rec


class DeckCoverTests(unittest.TestCase):
    def test_default_cover_is_stable_and_valid(self):
        a = flashdrill.deck_cover_for({}, "/decks/英文.md")
        b = flashdrill.deck_cover_for(None, "/decks/英文.md")
        self.assertEqual(a, b)
        self.assertFalse(a["custom"])
        self.assertIn(a["color"],
                      dict(flashdrill.DECK_COVER_COLORS))
        self.assertIn(a["icon"], flashdrill.DECK_COVER_ICONS)
        self.assertEqual(a["color_hex"],
                         dict(flashdrill.DECK_COVER_COLORS)[a["color"]])

    def test_set_clear_and_no_mutation(self):
        covers = flashdrill.set_deck_cover({}, "deck-1",
                                           "sky", "star")
        self.assertEqual(covers,
                         {"deck-1": {"color": "sky", "icon": "star"}})
        got = flashdrill.deck_cover_for(covers, "deck-1")
        self.assertTrue(got["custom"])
        self.assertEqual(got["color_hex"], "#3B82F6")
        cleared = flashdrill.set_deck_cover(covers, "deck-1",
                                            None, None)
        self.assertEqual(cleared, {})
        self.assertIn("deck-1", covers)  # input untouched
        # v3.10.519: one valid half sticks, the other half
        # is kept; both junk clears instead of storing a
        # broken cover.
        self.assertEqual(
            flashdrill.set_deck_cover(covers, "deck-1",
                                      "junk", "star"),
            {"deck-1": {"color": "sky", "icon": "star"}})
        self.assertEqual(
            flashdrill.set_deck_cover(covers, "deck-1",
                                      "junk", "junk"), {})

    def test_clean_covers_heals_junk(self):
        self.assertEqual(flashdrill.clean_deck_covers("junk"), {})
        self.assertEqual(flashdrill.clean_deck_covers(None), {})
        cleaned = flashdrill.clean_deck_covers({
            "ok": {"color": "mint", "icon": "book"},
            "bad-color": {"color": "junk", "icon": "book"},
            "bad-icon": {"color": "mint", "icon": "junk"},
            "not-dict": "sky",
            "all-junk": {"color": "junk", "icon": "junk"},
            "": {"color": "mint", "icon": "book"},
            42: {"color": "rose", "icon": "moon"},
        })
        # v3.10.519: the chosen half sticks (the other
        # half is the derived default); all-junk drops.
        self.assertEqual(cleaned["ok"],
                         {"color": "mint", "icon": "book"})
        self.assertEqual(cleaned["42"],
                         {"color": "rose", "icon": "moon"})
        self.assertEqual(cleaned["bad-color"]["icon"],
                         "book")
        self.assertEqual(cleaned["bad-icon"]["color"],
                         "mint")
        self.assertEqual(cleaned["not-dict"]["color"],
                         "sky")
        self.assertNotIn("all-junk", cleaned)
        self.assertNotIn("", cleaned)
        huge = {f"d{i}": {"color": "ink", "icon": "book"}
                for i in range(500)}
        self.assertEqual(len(flashdrill.clean_deck_covers(huge)),
                         flashdrill.DECK_COVER_MAX)

    def test_cover_icons_exist_on_desktop(self):
        for icon in flashdrill.DECK_COVER_ICONS:
            self.assertIn(icon, app.ICONS)


class TodayRecommendationTests(unittest.TestCase):
    def _deck(self):
        deck = cards(30)
        stats = {deck[0].id: seen(deck[0], right=0, wrong=2,
                                  reps=0, recent_results=[0, 0])}
        for card in deck[1:11]:
            stats[card.id] = seen(card)
        return deck, stats

    def test_plan_quotas_and_mix(self):
        deck, stats = self._deck()
        rec = flashdrill.today_recommendation(
            deck, stats, {}, {"daily_new": 5, "daily_review": 10},
            today=TODAY)
        self.assertEqual(rec["total"], 15)
        self.assertEqual(rec["mistakes"], 1)
        self.assertEqual(rec["due"], 9)
        self.assertEqual(rec["new"], 5)
        self.assertTrue(rec["plan_active"])
        self.assertEqual(rec["status"], "ready")
        ids = [c.id for c in rec["cards"]]
        self.assertEqual(len(ids), len(set(ids)))
        # Weakest mistake leads; buckets interleave after that.
        self.assertEqual(rec["cards"][0].question, "q0")

    def test_defaults_without_plan(self):
        deck = cards(100)
        rec = flashdrill.today_recommendation(
            deck, {}, {}, None, today=TODAY)
        self.assertFalse(rec["plan_active"])
        self.assertEqual(rec["review_quota"],
                         flashdrill.TODAY_DEFAULT_REVIEW)
        # New-card quota is a hard cap: no due/mistakes does not
        # backfill the session with extra new cards.
        self.assertEqual(rec["new"], flashdrill.TODAY_DEFAULT_NEW)
        self.assertEqual(rec["total"], flashdrill.TODAY_DEFAULT_NEW)
        self.assertEqual(rec["available_new"], 100)

    def test_mistake_cap_and_backfill(self):
        deck = cards(20)
        stats = {}
        for card in deck[:10]:  # all in the mistake book
            stats[card.id] = seen(card, right=0, wrong=2, reps=0,
                                  recent_results=[0, 0])
        rec = flashdrill.today_recommendation(
            deck, stats, {}, {"daily_new": 0, "daily_review": 6},
            today=TODAY)
        # Cap is half the review quota, but with no due/new cards
        # the session backfills from the book to reach quota.
        self.assertEqual(rec["total"], 6)
        self.assertEqual(rec["mistakes"], 6)

    def test_empty_and_rest_day(self):
        rec = flashdrill.today_recommendation(
            [], {}, {}, None, today=TODAY)
        self.assertEqual(rec["status"], "empty")
        self.assertEqual(rec["cards"], [])
        deck = cards(3)
        stats = {c.id: seen(c, due="2027-02-01", right=9)
                 for c in deck}
        rec = flashdrill.today_recommendation(
            deck, stats, {}, None, today=TODAY)
        self.assertEqual(rec["status"], "empty")  # never whole deck

    def test_one_card_and_duplicates_and_junk(self):
        one = cards(1)
        rec = flashdrill.today_recommendation(
            one + one, {one[0].id: "junk"}, {"junk": {}},
            {"daily_new": "x"}, today=TODAY)
        self.assertEqual(rec["total"], 1)
        self.assertEqual(rec["new"], 1)

    def test_smart_shuffle_stable_per_day(self):
        deck = cards(50)
        a = [c.id for c in flashdrill.smart_shuffle(deck, "2026-12-27")]
        b = [c.id for c in flashdrill.smart_shuffle(deck, "2026-12-27")]
        c = [c.id for c in flashdrill.smart_shuffle(deck, "2026-12-28")]
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(sorted(a), sorted(x.id for x in deck))
        rec1 = flashdrill.today_recommendation(
            deck, {}, {}, None, today=TODAY)
        rec2 = flashdrill.today_recommendation(
            deck, {}, {}, None, today=TODAY)
        self.assertEqual([x.id for x in rec1["cards"]],
                         [x.id for x in rec2["cards"]])

    def test_cli_today(self):
        import io
        import tempfile
        from contextlib import redirect_stdout
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "d.md"
            deck.write_text("Q: q1\nA: a1\n\nQ: q2\nA: a2\n",
                            encoding="utf-8")
            out = io.StringIO()
            from unittest import mock
            drilled = {}
            def fake_drill(selected, stats, **kwargs):
                drilled["cards"] = list(selected)
                return {"reviewed": len(selected),
                        "correct": len(selected), "best_streak": 1,
                        "elapsed": 1.0}
            with redirect_stdout(out), mock.patch.object(
                    flashdrill, "run_drill", fake_drill):
                code = flashdrill.main(
                    [str(deck), "--today", "--daily-new", "1",
                     "--daily-review", "0",
                     "--stats-file", str(Path(tmp) / "s.json")])
            self.assertEqual(code, 0)
            self.assertEqual(len(drilled["cards"]), 1)
            self.assertIn("Today's recommendation: 1 card(s)",
                          out.getvalue())


class RegressionTests(unittest.TestCase):
    def test_huge_csv_field_imports(self):
        text = "question,answer,tags\n" + "x" * 200000 + ",y\n"
        imported, warnings = flashdrill.parse_import_text(text)
        self.assertEqual(len(imported), 1)
        self.assertEqual(warnings, [])
        # Limit restored afterwards.
        import csv
        self.assertLess(csv.field_size_limit(), 16 * 1024 * 1024)

    def test_junk_folder_decks_string_heals(self):
        # v3.10.518: a bare string is ONE deck key (never
        # split into characters), like _deck_key_list.
        folders = flashdrill.clean_folders(
            [{"name": "x", "decks": "abc"}])
        self.assertEqual(folders[0]["decks"], ["abc"])
        deck = cards(2)
        merged = flashdrill.folder_cards(
            {"decks": "ab"}, [{"key": "a", "cards": deck}])
        self.assertEqual(merged, [])

    def test_junk_backup_settings_heal(self):
        # v3.9.1: junk settings heal; junk daily rejects.
        with self.assertRaises(ValueError):
            flashdrill.parse_backup({
                "kind": "cardmark-backup", "backup_version": 1,
                "stats": {}, "daily": "junk", "settings": "junk"})
        parsed = flashdrill.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {}, "daily": {}, "settings": "junk"})
        self.assertEqual(parsed["settings"], {})
        self.assertEqual(parsed["daily"], {})
        _stats, _daily, settings = flashdrill.merge_backup(
            {}, {}, parsed)
        self.assertEqual(settings, {})

    def test_junk_exam_minutes_heal(self):
        for junk in ("junk", float("nan"), float("inf"), None, -5, 0):
            exam = flashdrill.ExamSession(cards(1), minutes=junk)
            self.assertEqual(exam.limit_seconds, 600.0)
        exam = flashdrill.ExamSession(cards(1), minutes=99999)
        self.assertLessEqual(exam.limit_seconds, 24 * 3600)

    def test_all_modes_empty_one_long(self):
        junk = {"x": "junk"}
        for deck in ([], cards(1),
                     [flashdrill.Card("問" * 5000, "答" * 5000)]):
            self.assertEqual(
                flashdrill.dashboard_stats(
                    deck, junk, {}, today=TODAY)["total"],
                len(deck))
            for scope in flashdrill.PRACTICE_SCOPES:
                flashdrill.practice_scope_cards(
                    deck, junk, scope, today=TODAY)
            flashdrill.learn_queue(deck, junk, today=TODAY)
            board = flashdrill.match_board(deck, rng=random.Random(1))
            self.assertEqual(board["pairs"] * 2, len(board["tiles"]))
            for mode in flashdrill.TYPED_MODES:
                queue = flashdrill.typed_queue(deck, junk, mode)
                session = flashdrill.TypedSession(queue, mode=mode)
                self.assertEqual(session.total, len(queue))
            flashdrill.build_test_paper(deck, stats=junk) \
                if "stats" in flashdrill.build_test_paper \
                .__code__.co_varnames else \
                flashdrill.build_test_paper(deck)
            flashdrill.BlocksGame(deck)
            flashdrill.SprintGame(deck)
            flashdrill.study_plan_forecast(
                deck, junk, {}, {"daily_new": 5}, today=TODAY)
            flashdrill.today_recommendation(
                deck, junk, {}, None, today=TODAY)
            flashdrill.deck_summaries(deck, junk, today=TODAY)
            flashdrill.folder_summaries(
                [{"id": "folder-1", "name": "x", "decks": ["k"]}],
                [{"key": "k", "cards": deck}], junk, today=TODAY)

    def test_rapid_double_submit_all_sessions(self):
        one = cards(1)
        typed = flashdrill.TypedSession(one, mode="write")
        self.assertIsNotNone(typed.answer("a0"))
        self.assertIsNone(typed.answer("a0"))
        learn = flashdrill.LearnSession(one)
        learn.answer(True)
        learn.answer(True)
        self.assertIsNone(learn.answer(True))
        sprint = flashdrill.SprintGame(one, seconds=60)
        sprint.submit("a0")
        self.assertEqual(sprint.correct, 1)
        paper = flashdrill.build_test_paper(cards(2), count=2)
        test = flashdrill.TestSession(paper)
        while test.current:
            item = test.current
            test.answer(item["card"].answer
                        if item["kind"] == "written" else True)
        self.assertIsNone(test.answer(0))

    def test_shortcut_today(self):
        self.assertEqual(flashdrill.shortcut_action("y"), "today")
        self.assertIsNone(
            flashdrill.shortcut_action("y", typing=True))
        self.assertIn(("today", "Y"), flashdrill.KEYBOARD_SHORTCUTS)


class PerformanceTests(unittest.TestCase):
    def test_card_id_cache_and_mutation(self):
        card = flashdrill.Card("q", "a")
        first = card.id
        self.assertIs(card.id, first)  # cached object, no re-hash
        card.question = "q2"
        self.assertNotEqual(card.id, first)
        self.assertEqual(card.id, flashdrill.Card("q2", "a").id)

    def test_search_cache_and_mutation(self):
        deck = cards(10)
        self.assertEqual(len(flashdrill.search_cards(deck, "q3")), 1)
        deck[3].question = "renamed"
        self.assertEqual(flashdrill.search_cards(deck, "q3"), [])
        self.assertEqual(
            len(flashdrill.search_cards(deck, "renamed")), 1)

    def test_5000_card_hot_paths(self):
        deck = [flashdrill.Card(f"question {i} word{i}",
                                f"answer {i}", tags=[f"t{i % 50}"])
                for i in range(5000)]
        stats = {c.id: seen(c, due="2026-12-27" if i % 2
                            else "2027-01-10")
                 for i, c in enumerate(deck)}
        start = time.perf_counter()
        for _ in range(5):
            flashdrill.dashboard_stats(deck, stats, {}, today=TODAY)
            flashdrill.search_cards(deck, "word4999")
            flashdrill.mastery_summary(deck, stats)
            flashdrill.today_recommendation(
                deck, stats, {}, None, today=TODAY)
        elapsed = time.perf_counter() - start
        # Generous ceiling (slow CI): the pre-v3.7.2 code needed
        # ~0.9s for this loop locally; cached code ~0.25s.
        self.assertLess(elapsed, 4.0)


class DesktopUiTests(unittest.TestCase):
    def test_appstate_today_session(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            state = app.AppState(Path(tmp) / "stats.json")
            state.cards = cards(20)
            rec = state.today_recommendation(
                {"daily_new": 3, "daily_review": 0})
            self.assertEqual(rec["total"], 3)
            session = state.start_session_cards(rec["cards"])
            self.assertEqual(session.total, 3)
            self.assertFalse(session.revealed)

    def test_desktop_wiring_tokens(self):
        src = read("flashdrill_app.py")
        for token in ("_draw_today_row", "_on_dashboard_click",
                      "_start_today", "_open_cover_sheet",
                      "deck_covers", "today_start", "cover_title",
                      "shortcut_today", "cards_override",
                      'height=scaled_px(296)'):  # v3.8.4 DPI-scaled
            self.assertIn(token, src)
        # Only the reveal button/space reveals; card tap inert.
        self.assertIn("def _reveal", src)

    def test_strings_bilingual(self):
        for lang in ("zh", "en"):
            for key in ("today_title", "today_mix", "today_start",
                        "today_empty", "cover_title", "cover_hint",
                        "cover_color", "cover_icon", "cover_reset",
                        "shortcut_today"):
                self.assertIn(key, app.STRINGS[lang], (lang, key))


class MobileUiTests(unittest.TestCase):
    def test_mobile_wiring_tokens(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        for token in ("todayRecommendation", "cleanDeckCovers",
                      "deckCoverFor", "setDeckCover",
                      "renderTodayCard", "startToday",
                      "openCoverSheet", "deckCovers",
                      "cardsOverride", "shortcut_today"):
            self.assertIn(token, js)
        for token in ('id="today-card"', 'id="today-start"',
                      'id="today-cover"', 'id="cover-sheet"',
                      'id="deck-cover"'):
            # today-card is a class, the rest ids.
            self.assertIn(token.replace('id="today-card"',
                                        'class="today-card"'), html)
        for token in (".today-card", ".today-start",
                      ".deck-item-cover", "#cover-sheet",
                      ".cover-swatch", "prefers-reduced-motion"):
            self.assertIn(token, css)
        self.assertNotIn("<select", html)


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
        self.assertLess(changelog.index("## [3.7.2]"),
                        changelog.index("## [3.7.0]"))
        self.assertIn("牌組封面", changelog)
        self.assertIn("今日推薦", changelog)
        readme = read("README.md")
        self.assertIn("Deck covers + today's picks (v3.7.2)", readme)
        self.assertIn("牌組封面＋今日推薦（v3.7.2）", readme)
        for workflow in ("build-exe.yml", "build-apk.yml"):
            text = read(".github", "workflows", workflow)
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed
            self.assertIn("牌組封面", text, workflow)
            self.assertIn("今日推薦", text, workflow)


if __name__ == "__main__":
    unittest.main()
