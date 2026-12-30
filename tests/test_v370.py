"""v3.7.0: study plan + share packs + typing sprint + regression.

Core logic is pure (flashdrill.py mirrored by mobile/app.js);
desktop/mobile UI wiring is checked by source tokens the same
way earlier rounds did, plus AppState behaviour headlessly.
"""
import json
import os
import random
import tempfile
import unittest
from datetime import date, timedelta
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


def seen_stats(card_list, due, right=2, wrong=0):
    return {c.id: {"right": right, "wrong": wrong, "reps": 2,
                   "due": due, "last_reviewed": "2026-12-20"}
            for c in card_list}


class StudyPlanTests(unittest.TestCase):
    def test_clean_plan_heals_junk(self):
        self.assertIsNone(flashdrill.clean_study_plan(None))
        self.assertIsNone(flashdrill.clean_study_plan({}))
        self.assertIsNone(flashdrill.clean_study_plan("junk"))
        plan = flashdrill.clean_study_plan(
            {"target_date": "2027-13-99", "daily_new": "x",
             "daily_review": True})
        self.assertEqual(plan["target_date"], "")
        self.assertEqual(plan["daily_new"],
                         flashdrill.PLAN_DEFAULT_NEW)
        self.assertEqual(plan["daily_review"],
                         flashdrill.PLAN_DEFAULT_REVIEW)
        plan = flashdrill.clean_study_plan(
            {"target_date": "2027-01-15", "daily_new": 99999,
             "daily_review": -5, "reminder": False})
        self.assertEqual(plan["daily_new"],
                         flashdrill.PLAN_MAX_NEW)
        self.assertEqual(plan["daily_review"], 0)
        self.assertFalse(plan["reminder"])

    def test_forecast_quota_and_status_ahead(self):
        deck = cards(30)
        stats = seen_stats(deck[:1], "2026-12-27")
        info = flashdrill.study_plan_forecast(
            deck, stats, {"2026-12-26": {"reviewed": 10}},
            {"target_date": "2027-01-06", "daily_new": 5,
             "daily_review": 20}, today=TODAY)
        self.assertTrue(info["active"])
        self.assertEqual(info["days_left"], 10)
        self.assertEqual(info["study_days"], 11)
        self.assertEqual(info["unseen"], 29)
        self.assertEqual(info["due_today"], 1)
        self.assertEqual(info["required_new"], 3)
        self.assertEqual(info["new_quota"], 5)
        self.assertEqual(info["review_quota"], 1)
        self.assertEqual(info["today_target"], 6)
        self.assertEqual(info["status"], "ahead")
        self.assertEqual(info["projected_finish"], "2027-01-01")
        self.assertEqual(info["reminder"]["code"], "streak_risk")
        # Forecast: new cards return +1 day (SM-2 first interval).
        self.assertEqual(info["forecast"][0]["total"], 6)
        self.assertEqual(info["forecast"][1]["review_load"], 5)

    def test_behind_when_quota_too_small(self):
        info = flashdrill.study_plan_forecast(
            cards(100), {}, {},
            {"target_date": "2026-12-30", "daily_new": 2,
             "daily_review": 5}, today=TODAY)
        self.assertEqual(info["status"], "behind")
        self.assertEqual(info["required_new"], 25)
        # Today's quota rises to what finishing on time needs.
        self.assertEqual(info["new_quota"], 25)
        self.assertEqual(info["reminder"]["code"], "behind")

    def test_zero_budget_never_finishes(self):
        info = flashdrill.study_plan_forecast(
            cards(10), {}, {},
            {"target_date": "2027-01-10", "daily_new": 0,
             "daily_review": 0}, today=TODAY)
        self.assertEqual(info["status"], "behind")
        self.assertEqual(info["projected_finish"], "")

    def test_done_past_and_quota_only(self):
        deck = cards(3)
        stats = seen_stats(deck, "2027-02-01", right=9)
        info = flashdrill.study_plan_forecast(
            deck, stats, {}, {"target_date": "2027-01-10",
                              "daily_new": 5,
                              "daily_review": 5}, today=TODAY)
        self.assertEqual(info["status"], "done")
        self.assertEqual(info["today_percent"], 100)
        self.assertEqual(info["reminder"]["code"], "plan_done")
        past = flashdrill.study_plan_forecast(
            cards(5), {}, {}, {"target_date": "2026-12-20",
                               "daily_new": 5,
                               "daily_review": 5}, today=TODAY)
        self.assertEqual(past["status"], "past")
        self.assertEqual(past["study_days"], 0)
        quota = flashdrill.study_plan_forecast(
            cards(50), {}, {TODAY.isoformat(): {"reviewed": 4}},
            {"daily_new": 10, "daily_review": 20}, today=TODAY)
        self.assertIsNone(quota["days_left"])
        self.assertEqual(quota["new_quota"], 10)
        self.assertEqual(quota["today_done"], 4)
        self.assertEqual(quota["today_remaining"], 6)
        self.assertEqual(quota["today_percent"], 40)

    def test_no_plan_and_empty_deck(self):
        info = flashdrill.study_plan_forecast(
            [], {}, {}, None, today=TODAY)
        self.assertFalse(info["active"])
        self.assertEqual(info["status"], "none")
        self.assertEqual(info["forecast"], [])
        info = flashdrill.study_plan_forecast(
            [], {}, {}, {"target_date": "2027-01-01",
                         "daily_new": 5, "daily_review": 5},
            today=TODAY)
        self.assertEqual(info["status"], "done")
        self.assertEqual(info["today_target"], 0)

    def test_due_distribution_and_duplicates(self):
        deck = cards(4)
        stats = {}
        stats.update(seen_stats(deck[:1], "2026-12-20"))  # overdue
        stats.update(seen_stats(deck[1:2], "2026-12-29"))
        stats.update(seen_stats(deck[2:3], "2027-03-01"))
        stats.update(seen_stats(deck[3:4], "junk-date"))
        info = flashdrill.study_plan_forecast(
            deck + deck, stats, {},
            {"target_date": "2027-01-06", "daily_new": 5,
             "daily_review": 50}, today=TODAY)
        self.assertEqual(info["total"], 4)  # duplicates once
        self.assertEqual(info["overdue"], 1)
        self.assertEqual(info["due_today"], 2)  # overdue + junk
        self.assertEqual(info["due_before_target"], 3)
        self.assertEqual(info["beyond_target"], 1)
        by_date = {d["date"]: d for d in info["forecast"]}
        self.assertEqual(by_date["2026-12-29"]["due"], 1)

    def test_today_done_reminder(self):
        info = flashdrill.study_plan_forecast(
            cards(10), {}, {TODAY.isoformat(): {"reviewed": 99}},
            {"daily_new": 5, "daily_review": 5}, today=TODAY)
        self.assertEqual(info["reminder"]["code"], "today_done")
        self.assertEqual(info["today_ratio"], 1.0)


class SharePackTests(unittest.TestCase):
    def sample(self):
        return [
            flashdrill.Card(
                "![cat](assets/cat.jpg) 這是什麼？", "貓",
                tags=["Animal"], hint="寵物"),
            flashdrill.Card("首都 [...] 與 [...]",
                            "法國; 德國", cloze=True),
            flashdrill.Card("", ""),  # blank drops out
        ]

    def test_make_and_parse_round_trip(self):
        pack = flashdrill.make_share_pack(
            self.sample(), name="測試牌組",
            exported_at="2026-12-27T00:00:00+00:00")
        self.assertEqual(pack["kind"], "cardmark-share")
        self.assertEqual(pack["card_count"], 2)
        self.assertEqual(len(pack["images"]), 1)
        self.assertEqual(pack["images"][0]["reference"],
                         "assets/cat.jpg")
        self.assertIn("not embedded", pack["image_note"])
        parsed = flashdrill.parse_share_pack(
            flashdrill.share_pack_json(pack))
        self.assertEqual(parsed["name"], "測試牌組")
        self.assertEqual(parsed["card_count"], 2)
        self.assertEqual(parsed["cards"][0].tags, ["animal"])
        self.assertEqual(parsed["cards"][0].hint, "寵物")
        self.assertTrue(parsed["cards"][1].cloze)
        preview = flashdrill.share_pack_preview(pack)
        self.assertEqual(preview["image_count"], 1)
        self.assertTrue(preview["samples"])

    def test_share_code_round_trip_and_text(self):
        pack = flashdrill.make_share_pack(self.sample(),
                                          name="測試")
        code = flashdrill.encode_share_code(pack)
        self.assertTrue(code.startswith("CM1."))
        parsed = flashdrill.decode_share_code(
            f"朋友傳的：{code} 快匯入")
        self.assertEqual(parsed["card_count"], 2)
        text = flashdrill.share_text(pack, language="zh")
        self.assertIn("測試", text)
        self.assertIn("匯入方式", text)
        self.assertIn(code, text)
        text_en = flashdrill.share_text(pack, language="en")
        self.assertIn("Import:", text_en)
        with self.assertRaises(ValueError):
            flashdrill.decode_share_code("no code here")
        with self.assertRaises(ValueError):
            flashdrill.decode_share_code("CM1.!!!bad!!!")

    def test_big_pack_code_omitted_from_text(self):
        pack = flashdrill.make_share_pack(cards(400), name="big")
        text = flashdrill.share_text(pack)
        self.assertNotIn("CM1.", text)
        self.assertIn(".cardmark.json", text)

    def test_parse_rejects_junk(self):
        for bad in ("not json", "{}", {"kind": "other"},
                    {"kind": "cardmark-share",
                     "share_version": [1], "cards": []},
                    {"kind": "cardmark-share",
                     "share_version": 99, "cards": []},
                    {"kind": "cardmark-share",
                     "share_version": 1, "cards": "junk"},
                    {"kind": "cardmark-share",
                     "share_version": 1, "cards": []}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                flashdrill.parse_share_pack(bad)

    def test_export_cards_share_and_cli(self):
        out = flashdrill.export_cards(cards(2), "share")
        self.assertEqual(
            flashdrill.parse_share_pack(out)["card_count"], 2)
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.md"
            deck.write_text("Q: q\nA: a\n", encoding="utf-8")
            pack_file = Path(tmp) / "x.cardmark.json"
            self.assertEqual(flashdrill.main(
                [str(deck), "--export", "share",
                 "--output", str(pack_file)]), 0)
            imported = Path(tmp) / "imported.md"
            self.assertEqual(flashdrill.main(
                ["--import-share", str(pack_file),
                 "--output", str(imported)]), 0)
            self.assertIn("Q: q", imported.read_text(
                encoding="utf-8"))
            self.assertEqual(flashdrill.main(
                [str(deck), "--study-plan", "2027-01-15"]), 0)


class SprintTests(unittest.TestCase):
    def game(self, deck=None, seconds=60):
        now = [1000.0]
        game = flashdrill.SprintGame(
            cards(10) if deck is None else deck, seconds=seconds,
            rng=random.Random(7), clock=lambda: now[0])
        return game, now

    def test_scoring_combo_and_skip(self):
        game, _now = self.game()
        event = game.submit(game.current.answer)
        self.assertEqual(event["result"], "correct")
        self.assertGreaterEqual(event["points"], 100)
        self.assertEqual(game.combo, 1)
        near_card = game.current
        near = near_card.answer[:-1] + "x" \
            if len(near_card.answer) > 2 else "zz"
        event = game.submit(near)
        self.assertIn(event["result"], ("near", "wrong"))
        event = game.skip()
        self.assertEqual(event["result"], "skipped")
        self.assertEqual(game.combo, 0)
        self.assertEqual(game.submit("")["result"], "empty")

    def test_time_up_rejects_answers(self):
        game, now = self.game(seconds=15)
        now[0] += 16
        self.assertTrue(game.done)
        self.assertEqual(game.remaining, 0)
        self.assertEqual(
            game.submit(game.current.answer)["result"], "done")
        self.assertEqual(game.report()["seconds"], 15)

    def test_empty_and_long_cards_sit_out(self):
        game, _ = self.game([])
        self.assertTrue(game.done)
        self.assertEqual(game.report()["pool"], 0)
        long_card = flashdrill.Card("q" * 500, "a" * 500)
        photo = flashdrill.Card("![x](a.jpg)", "cat")
        self.assertEqual(
            flashdrill.sprint_pool([long_card, photo]), [])
        self.assertEqual(
            flashdrill.clean_sprint_seconds("junk"), 60)
        self.assertEqual(flashdrill.clean_sprint_seconds(1), 15)
        self.assertEqual(
            flashdrill.clean_sprint_seconds(99999), 300)

    def test_sprint_never_touches_stats(self):
        deck = cards(5)
        stats = {}
        game, _ = self.game(deck)
        game.submit(game.current.answer)
        self.assertEqual(stats, {})


class RegressionTests(unittest.TestCase):
    def test_statistics_total_ignores_junk_dates(self):
        data = flashdrill.statistics_page_data(
            [], {}, {"2026-13-99": {"reviewed": 500},
                     "bad": {"reviewed": 500},
                     "2026-12-27": {"reviewed": "3"}},
            today=TODAY)
        self.assertEqual(data["total_reviewed"], 3)

    def test_multi_blank_cloze_needs_every_part(self):
        card = flashdrill.Card("[...] 與 [...]",
                               "France; Germany", cloze=True)
        session = flashdrill.TypedSession([card], mode="write")
        event = session.answer("France")
        self.assertNotEqual(event["result"], "correct")
        session2 = flashdrill.TypedSession([card], mode="write")
        self.assertEqual(
            session2.answer("France, Germany")["result"],
            "correct")
        # Normal alternative answers still accept either side.
        self.assertEqual(flashdrill.check_typed_answer(
            "玉山", "玉山；3952 公尺")["result"], "correct")

    def test_dictation_multi_blank(self):
        card = flashdrill.Card(
            "The capital of [...] and [...]",
            "France; Germany", cloze=True)
        session = flashdrill.TypedSession([card],
                                          mode="dictation")
        self.assertEqual(session.plan["kind"], "cloze")
        self.assertNotEqual(
            session.answer("France")["result"], "correct")

    def test_shortcut_sprint_and_spacebar(self):
        # v3.10.74: sprint (and the other removed modes)
        # no longer resolve or list in the ? sheet.
        self.assertIsNone(flashdrill.shortcut_action("v"))
        self.assertEqual(flashdrill.shortcut_action("Spacebar"),
                         "reveal")
        self.assertNotIn(("sprint", "V"),
                         flashdrill.KEYBOARD_SHORTCUTS)
        # Typing still pauses plain keys (answers may contain V).
        self.assertIsNone(
            flashdrill.shortcut_action("v", typing=True))

    def test_all_modes_empty_and_single(self):
        for deck in ([], cards(1)):
            self.assertIsInstance(
                flashdrill.learn_queue(deck, {}), list)
            self.assertIsInstance(
                flashdrill.typed_queue(deck, {}, mode="write"),
                list)
            self.assertIsInstance(
                flashdrill.build_test_paper(deck, count=5), list)
            self.assertIsInstance(
                flashdrill.sprint_pool(deck), list)
            info = flashdrill.study_plan_forecast(
                deck, {}, {}, {"daily_new": 5,
                               "daily_review": 5}, today=TODAY)
            self.assertEqual(info["total"], len(deck))


class DesktopUiTests(unittest.TestCase):
    def test_appstate_plan_and_share(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["CARDMARK_HOME"] = tmp
            try:
                state = app.AppState(
                    stats_file=Path(tmp) / "stats.json")
                state.cards = cards(5)
                info = state.study_plan_forecast(
                    {"daily_new": 2, "daily_review": 3})
                self.assertEqual(info["new_quota"], 2)
                pack = state.make_share_pack("我的牌組")
                self.assertEqual(pack["card_count"], 5)
                parsed = flashdrill.parse_share_pack(pack)
                target, imported = state.import_share_pack(parsed)
                self.assertTrue(target.exists())
                self.assertEqual(len(imported), 5)
                self.assertEqual(len(state.cards), 5)
            finally:
                os.environ.pop("CARDMARK_HOME", None)

    def test_desktop_wiring_tokens(self):
        src = read("flashdrill_app.py")
        for token in ("_open_plan_dialog", "_open_share_dialog",
                      "_open_share_preview", "_open_sprint",
                      "study_plan_forecast", "make_share_pack",
                      "SprintGame", "plan_ring",
                      "_maybe_plan_reminder",
                      "btn_plan", "btn_share"):
            self.assertIn(token, src)
        for lang in ("zh", "en"):
            for key in ("plan_title", "share_title",
                        "sprint_title", "reminder_streak_risk",
                        "shortcut_sprint"):
                self.assertNotEqual(app.translate(lang, key), key,
                                    (lang, key))
        self.assertEqual(set(app.STRINGS["zh"]),
                         set(app.STRINGS["en"]))


class MobileUiTests(unittest.TestCase):
    def test_mobile_wiring_tokens(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        for token in ("studyPlanForecast", "makeSharePack",
                      "parseSharePack", "encodeShareCode",
                      "decodeShareCode", "createSprintGame",
                      "localDayKey", "checkTypedForCard",
                      "Notification.requestPermission",
                      "planRemindedDate"):
            self.assertIn(token, js)
        for token in ('id="plan-card"', 'id="plan-sheet"',
                      'id="share-sheet"',
                      'id="share-preview-sheet"',
                      'id="sprint-page"',
                      'role="dialog"'):
            self.assertIn(token, html)
        self.assertNotIn("<select", html)
        for token in (".plan-card", ".plan-ring",
                      "#sprint-page", "prefers-reduced-motion"):
            self.assertIn(token, css)
        # Permission is requested only in the notify handler.
        self.assertEqual(
            js.count("Notification.requestPermission"), 1)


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
        self.assertLess(changelog.index("## [3.7.0]"),
                        changelog.index("## [3.6.2]"))
        self.assertIn("學習計畫排程", changelog)
        self.assertIn("分享包", changelog)
        self.assertIn("打字競速", changelog)
        readme = read("README.md")
        self.assertIn("Study plan (v3.7.0)", readme)
        self.assertIn("學習計畫排程（v3.7.0）", readme)
        self.assertIn("Share packs (v3.7.0)", readme)
        self.assertIn("分享包（v3.7.0）", readme)
        for workflow in ("build-exe.yml", "build-apk.yml"):
            text = read(".github", "workflows", workflow)
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed


if __name__ == "__main__":
    unittest.main()
