"""v3.4.0: TTS text/language, multiple choice, timed exam,
deck summaries, and desktop<->mobile progress backup/restore."""
import json
import random
import unittest
from pathlib import Path

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


def deck(n=6):
    return [flashdrill.Card(f"Question {i}?", f"Answer {i}",
                            tags=["geo"] if i % 2 else ["sci"],
                            source=f"deck{i % 2}.md")
            for i in range(n)]


class SpeechTests(unittest.TestCase):
    def test_speech_text_strips_markdown_and_images(self):
        self.assertEqual(
            flashdrill.speech_text("![cat](a.jpg) **What** is {{this}}?"),
            "What is this?")
        self.assertEqual(flashdrill.speech_text("![x](a.jpg)"), "")

    def test_language_detection(self):
        self.assertEqual(
            flashdrill.detect_speech_language("台灣最高的山"), "zh-TW")
        self.assertEqual(
            flashdrill.detect_speech_language("What is HTTP?"), "en-US")
        self.assertEqual(
            flashdrill.detect_speech_language("ありがとう"), "ja-JP")
        self.assertEqual(
            flashdrill.detect_speech_language("안녕하세요"), "ko-KR")

    def test_windows_tts_passes_text_via_env_not_script(self):
        built = app.tts_command("'; Remove-Item C:\\ #", "en-US",
                                platform="win32",
                                which=lambda _x: None)
        argv, env = built
        self.assertIn("System.Speech", argv[-1])
        self.assertNotIn("Remove-Item", argv[-1])
        self.assertIn("Remove-Item", env["CARDMARK_TTS_TEXT"])
        self.assertEqual(env["CARDMARK_TTS_LANG"], "en-US")

    def test_linux_tts_graceful_without_voice(self):
        self.assertIsNone(app.tts_command(
            "hello", "en-US", platform="linux", which=lambda _x: None))
        argv, _env = app.tts_command(
            "hello", "en-US", platform="linux",
            which=lambda x: "/usr/bin/" + x if x == "spd-say" else None)
        self.assertEqual(argv[0], "spd-say")

    def test_speak_empty_is_false_not_crash(self):
        self.assertFalse(app.speak_text("![x](a.jpg)"))


class MultipleChoiceTests(unittest.TestCase):
    def test_four_unique_options_with_correct(self):
        cards = deck()
        built = flashdrill.make_multiple_choice(
            cards[0], cards, rng=random.Random(7))
        self.assertEqual(len(built["options"]), 4)
        self.assertEqual(len(set(built["options"])), 4)
        self.assertEqual(built["options"][built["correct_index"]],
                         "Answer 0")

    def test_same_tag_distractors_preferred(self):
        cards = deck(8)
        built = flashdrill.make_multiple_choice(
            cards[0], cards, rng=random.Random(3))
        # card 0 is #sci; same-tag answers are even indices
        distractors = [o for o in built["options"] if o != "Answer 0"]
        self.assertTrue(all(int(o.split()[1]) % 2 == 0
                            for o in distractors))

    def test_small_deck_degrades(self):
        cards = deck(2)
        built = flashdrill.make_multiple_choice(
            cards[0], cards, rng=random.Random(1))
        self.assertEqual(len(built["options"]), 2)
        self.assertIsNone(flashdrill.make_multiple_choice(
            cards[0], cards[:1], rng=random.Random(1)))
        dupes = [flashdrill.Card("Q1", "Same"),
                 flashdrill.Card("Q2", "same!")]
        self.assertIsNone(flashdrill.make_multiple_choice(
            dupes[0], dupes, rng=random.Random(1)))

    def test_reverse_mode_uses_questions(self):
        cards = deck()
        built = flashdrill.make_multiple_choice(
            cards[1], cards, reverse=True, rng=random.Random(2))
        self.assertEqual(built["correct"], "Question 1?")

    def test_session_grades_good_and_again(self):
        cards = deck()
        stats = {}
        session = app.SessionController(cards, stats)
        session.answer_multiple_choice(True)
        self.assertEqual(stats[cards[0].id]["right"], 1)
        session.answer_multiple_choice(False)
        self.assertEqual(stats[cards[1].id]["wrong"], 1)


class ExamTests(unittest.TestCase):
    def test_report_score_and_missed(self):
        cards = deck(4)
        now = [1000.0]
        exam = flashdrill.ExamSession(
            cards, minutes=10, clock=lambda: now[0])
        exam.answer(cards[0], True)
        exam.answer(cards[1], False)
        now[0] += 95
        report = exam.finish()
        self.assertEqual(report["score"], 25)
        self.assertEqual(report["correct"], 1)
        self.assertEqual(report["elapsed_text"], "1m 35s")
        self.assertEqual(len(report["missed_cards"]), 3)

    def test_expiry_blocks_answers(self):
        cards = deck(3)
        now = [0.0]
        exam = flashdrill.ExamSession(
            cards, minutes=1, clock=lambda: now[0])
        self.assertTrue(exam.answer(cards[0], True))
        now[0] = 61.0
        self.assertTrue(exam.expired)
        self.assertFalse(exam.answer(cards[1], True))
        self.assertEqual(exam.remaining(), 0)


class DeckSummaryTests(unittest.TestCase):
    def test_grouped_counts_and_due(self):
        cards = deck(6)
        stats = {cards[0].id: {"due": "2999-01-01", "favorite": True}}
        summaries = flashdrill.deck_summaries(cards, stats)
        self.assertEqual([s["name"] for s in summaries],
                         ["deck0.md", "deck1.md"])
        self.assertEqual(summaries[0]["cards"], 3)
        self.assertEqual(summaries[0]["due"], 2)  # one not due yet
        self.assertEqual(summaries[0]["favorites"], 1)


class BackupTests(unittest.TestCase):
    def test_round_trip_and_rekey_from_mobile_shape(self):
        cards = deck(3)
        # Mobile-shaped backup: foreign keys, q/a inside records.
        mobile = {
            "kind": "cardmark-backup", "backup_version": 1,
            "exported_at": "2026-12-25T00:00:00Z",
            "stats": {"deadbeefcafe": {
                "right": 5, "wrong": 1, "favorite": True,
                "question": cards[0].question,
                "answer": cards[0].answer}},
            "daily": {"2026-12-25": {"reviewed": 6, "correct": 5}},
            "settings": {"language": "zh", "theme": "night"},
        }
        parsed = flashdrill.parse_backup(json.dumps(mobile))
        stats, daily, settings = flashdrill.merge_backup(
            {}, {}, parsed, mode="merge", cards=cards)
        self.assertIn(cards[0].id, stats)  # re-keyed to desktop id
        self.assertTrue(stats[cards[0].id]["favorite"])
        self.assertEqual(daily["2026-12-25"]["reviewed"], 6)
        self.assertEqual(settings["theme"], "night")

    def test_merge_keeps_newer_and_ors_favorite(self):
        cards = deck(2)
        current = {cards[0].id: {"right": 9, "wrong": 0,
                                 "question": cards[0].question,
                                 "answer": cards[0].answer}}
        backup = flashdrill.make_backup(
            {cards[0].id: {"right": 1, "wrong": 0, "favorite": True}},
            {"2026-12-25": {"reviewed": 1, "correct": 1}},
            {}, cards=cards)
        stats, daily, _ = flashdrill.merge_backup(
            current, {"2026-12-25": {"reviewed": 9, "correct": 9}},
            flashdrill.parse_backup(backup), mode="merge", cards=cards)
        self.assertEqual(stats[cards[0].id]["right"], 9)
        self.assertTrue(stats[cards[0].id]["favorite"])
        self.assertEqual(daily["2026-12-25"]["reviewed"], 9)

    def test_overwrite_replaces(self):
        cards = deck(2)
        # v3.10.17: empty-shell overwrite is blocked; a real
        # backup still replaces wholesale.
        empty = flashdrill.make_backup({}, {}, {}, cards=cards)
        with self.assertRaises(ValueError):
            flashdrill.merge_backup(
                {cards[0].id: {"right": 3}},
                {"2026-12-25": {"reviewed": 3, "correct": 3}},
                flashdrill.parse_backup(empty), mode="overwrite")
        backup = flashdrill.make_backup(
            {cards[1].id: {"right": 1, "wrong": 0}},
            {"2026-12-26": {"reviewed": 1, "correct": 1}},
            {}, cards=cards)
        stats, daily, _ = flashdrill.merge_backup(
            {cards[0].id: {"right": 3}},
            {"2026-12-25": {"reviewed": 3, "correct": 3}},
            flashdrill.parse_backup(backup), mode="overwrite")
        self.assertNotIn(cards[0].id, stats)
        self.assertNotIn("2026-12-25", daily)

    def test_bad_backup_rejected(self):
        with self.assertRaises(ValueError):
            flashdrill.parse_backup('{"kind": "other"}')
        with self.assertRaises(ValueError):
            flashdrill.parse_backup("not json")
        with self.assertRaises(ValueError):
            flashdrill.parse_backup(
                {"kind": "cardmark-backup", "backup_version": 99})

    def test_appstate_backup_apply(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            state = app.AppState(stats_file=Path(tmp) / "stats.json")
            state.cards = deck(3)
            state.stats = {state.cards[0].id: {"right": 2, "wrong": 0}}
            backup = state.make_backup({"language": "en"})
            self.assertEqual(backup["kind"], "cardmark-backup")
            self.assertEqual(backup["app_version"], _V)
            state.stats = {}
            settings = state.apply_backup(
                flashdrill.parse_backup(backup), "merge")
            self.assertEqual(settings["language"], "en")
            self.assertEqual(
                state.stats[state.cards[0].id]["right"], 2)
            self.assertTrue((Path(tmp) / "stats.json").exists())


class WiringTests(unittest.TestCase):
    def test_version_340_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"',
                      (ROOT / "pyproject.toml").read_text("utf-8"))
        package = json.loads((ROOT / "package.json").read_text("utf-8"))
        self.assertEqual(package["version"], _V)
        self.assertIn(f"cardmark-v{_V}",
                      (ROOT / "mobile" / "sw.js").read_text("utf-8"))

    def test_desktop_and_mobile_have_v34_controls(self):
        desktop = (ROOT / "flashdrill_app.py").read_text("utf-8")
        for token in ("btn_speak_q", "btn_mc", "btn_exam", "btn_more",
                      "btn_backup_export", "btn_backup_import",
                      "speak_text", "_open_decks", "_start_exam"):
            self.assertIn(token, desktop)
        html = (ROOT / "mobile" / "index.html").read_text("utf-8")
        for token in ('id="speak-q"', 'id="mc-mode"', 'id="exam-mode"',
                      'id="deck-open"', 'id="deck-sheet"', 'id="backup-export"',
                      'id="backup-file"', "multiple"):
            self.assertIn(token, html)
        js = (ROOT / "mobile" / "app.js").read_text("utf-8")
        for token in ("speechSynthesis", "makeMultipleChoice",
                      "startExam", "makeBackup", "mergeBackupData",
                      "switchDeck"):
            self.assertIn(token, js)

    def test_strings_bilingual(self):
        self.assertEqual(sorted(app.STRINGS["zh"]),
                         sorted(app.STRINGS["en"]))
        for key in ("speak_question", "multiple_choice", "exam",
                    "decks", "backup_export", "backup_import"):
            self.assertIn(key, app.STRINGS["zh"])
            self.assertIn(key, app.STRINGS["en"])


if __name__ == "__main__":
    unittest.main()
