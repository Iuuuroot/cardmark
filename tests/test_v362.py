"""v3.7.0: Dictation + keyboard shortcuts/a11y + v3.6.1 regression.

Covers the dictation plan/session core, the shared shortcut
mapping, the regression fixes (legacy mistake-book demotion,
junk badge inputs, statistics language/theme/keyboard, mobile
sheet race) and both UIs' wiring.
"""
import json
import math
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


class RegressionTests(unittest.TestCase):
    def test_empty_mistake_book_stays_empty(self):
        cards = [Card("q1", "a1"), Card("q2", "a2")]
        self.assertEqual(
            flashdrill.practice_scope_cards(cards, {}, "mistakes"),
            [])
        summary = flashdrill.mistake_summary(cards, {})
        self.assertEqual(summary["mistakes"], 0)

    def test_legacy_mistake_demotes_then_graduates(self):
        card = Card("q", "a")
        rec = {"right": 1, "wrong": 3, "reps": 0}
        stats = {card.id: rec}
        self.assertTrue(flashdrill.in_mistake_book(rec))
        before = flashdrill.mistake_score(rec)
        flashdrill.sm2_update(rec, 3, today=TODAY)
        # One correct demotes; it must not graduate instantly.
        self.assertTrue(flashdrill.in_mistake_book(rec))
        self.assertLess(flashdrill.mistake_score(rec), before)
        self.assertEqual(rec["recent_results"], [0, 1])
        flashdrill.sm2_update(rec, 3, today=TODAY)
        self.assertFalse(flashdrill.in_mistake_book(rec))
        self.assertEqual(
            flashdrill.mistake_cards([card], stats), [])

    def test_legacy_mistake_wrong_stays(self):
        rec = {"right": 0, "wrong": 2, "reps": 0}
        flashdrill.sm2_update(rec, 1, today=TODAY)
        self.assertTrue(flashdrill.in_mistake_book(rec))
        self.assertEqual(rec["recent_results"], [0, 0])

    def test_recent_results_junk_filtered(self):
        rec = {"right": 1, "wrong": 1,
               "recent_results": [float("nan"), float("inf"),
                                  True, 0]}
        self.assertEqual(flashdrill._recent_results(rec), [1, 0])
        flashdrill.sm2_update(rec, 3, today=TODAY)
        self.assertTrue(all(
            math.isfinite(x) for x in rec["recent_results"]))

    def test_junk_daily_cannot_unlock_badges(self):
        badges = flashdrill.achievement_badges(
            [], {}, {"bad": {"reviewed": 9999},
                     "2026-02-30": {"reviewed": 9999}}, None,
            today=TODAY)
        self.assertFalse(any(b["unlocked"] for b in badges))
        good = flashdrill.achievement_badges(
            [], {}, {"2026-12-20": {"reviewed": 12}}, None,
            today=TODAY)
        self.assertTrue(good[0]["unlocked"])  # retroactive

    def test_match_best_junk_cannot_unlock(self):
        for junk in (True, float("nan"), float("inf"), "fast"):
            badges = flashdrill.achievement_badges(
                [], {}, {}, junk, today=TODAY)
            match = [b for b in badges if b["kind"] == "match"]
            self.assertFalse(any(b["unlocked"] for b in match),
                             repr(junk))

    def test_desktop_stats_language_theme_keyboard_wiring(self):
        src = read("flashdrill_app.py")
        self.assertIn("_refresh_stats_page_language", src)
        self.assertIn("stats_was_open", src)
        for token in ('"<Prior>"', '"<Next>"', '"<Home>"',
                      '"<End>"'):
            self.assertIn(token, src)
        self.assertIn("_match_best_seconds", src)

    def test_mobile_sheet_race_guard(self):
        js = read("mobile", "app.js")
        self.assertIn("function showSheet", js)
        self.assertIn("function hideSheet", js)
        self.assertIn("sheetToken", js)
        self.assertNotIn(
            "setTimeout(() => { sheet.hidden = true; }, 220)", js)


class DictationCoreTests(unittest.TestCase):
    def test_normal_card_plan(self):
        plan = flashdrill.dictation_plan(
            Card("法國首都？", "The capital is Paris."))
        self.assertEqual(plan["kind"], "answer")
        self.assertEqual(plan["speak_text"],
                         "The capital is Paris.")
        self.assertEqual(plan["expected"],
                         "The capital is Paris.")
        self.assertEqual(plan["prompt"], "法國首都？")

    def test_cloze_card_reads_full_sentence(self):
        plan = flashdrill.dictation_plan(Card(
            "The capital is [...].", "Paris", cloze=True))
        self.assertEqual(plan["kind"], "cloze")
        self.assertIn("Paris", plan["speak_text"])
        self.assertNotIn("[...]", plan["speak_text"])
        self.assertEqual(plan["expected"], "Paris")
        self.assertIn("[...]", plan["prompt"])

    def test_long_answer_reads_question(self):
        plan = flashdrill.dictation_plan(Card(
            "What is the capital of France?",
            "word " * 60))
        self.assertEqual(plan["kind"], "question")
        self.assertEqual(plan["expected"],
                         "What is the capital of France?")

    def test_ineligible_cards(self):
        self.assertIsNone(flashdrill.dictation_plan(
            Card("![photo](x.png)", "Paris")))
        self.assertIsNone(flashdrill.dictation_plan(
            Card("same", "same")))
        self.assertIsNone(flashdrill.dictation_plan(
            Card("q " * 100, "a " * 100)))

    def test_hint_only_first_letter(self):
        hint = flashdrill.dictation_hint("The capital is Paris.")
        self.assertEqual(hint["first"], "T")
        self.assertEqual(hint["words"], 4)
        self.assertGreater(hint["characters"], 10)

    def test_speech_rate_cleaning(self):
        self.assertEqual(flashdrill.clean_speech_rate(0.65), 0.65)
        self.assertEqual(flashdrill.clean_speech_rate(99), 1.5)
        self.assertEqual(flashdrill.clean_speech_rate(0.01), 0.6)
        for junk in (True, "fast", float("nan"), None):
            self.assertEqual(
                flashdrill.clean_speech_rate(junk), 1.0)

    def session(self, cards):
        return flashdrill.TypedSession(cards, mode="dictation")

    def test_clean_first_try_is_good(self):
        s = self.session([Card("首都？", "Paris")])
        event = s.answer("paris")
        self.assertEqual(event["result"], "correct")
        self.assertEqual(event["grade"], 3)
        self.assertEqual(s.report()["first_try_correct"], 1)

    def test_hint_makes_hard_not_first_try(self):
        s = self.session([Card("首都？", "Paris")])
        self.assertEqual(s.request_hint()["first"], "P")
        event = s.answer("Paris")
        self.assertEqual(event["grade"], 2)
        self.assertEqual(s.report()["first_try_correct"], 0)

    def test_near_keeps_trying_and_replays(self):
        s = self.session([Card("首都？", "Paris")])
        event = s.answer("Paros")
        self.assertEqual(event["result"], "near")
        self.assertTrue(event["replay"])
        self.assertEqual(s.answer("Paris")["grade"], 2)

    def test_one_wrong_then_correct_is_hard(self):
        s = self.session([Card("首都？", "Paris")])
        event = s.answer("London")
        self.assertEqual(event["result"], "wrong")
        self.assertTrue(event["replay"])
        self.assertEqual(event["first_hint"]["first"], "P")
        self.assertEqual(s.answer("Paris")["grade"], 2)

    def test_two_wrong_copying_is_again(self):
        s = self.session([Card("首都？", "Paris")])
        s.answer("London")
        event = s.answer("Berlin")
        self.assertEqual(s.phase, "copying")
        self.assertEqual(s.answer("Madrid")["result"],
                         "copy_wrong")
        done = s.answer("Paris")
        self.assertEqual(done["grade"], 1)

    def test_huge_paste_stays_fast(self):
        s = self.session([Card("首都？", "Paris")])
        start = time.time()
        self.assertEqual(s.answer("x" * 100000)["result"],
                         "wrong")
        self.assertLess(time.time() - start, 1.0)

    def test_queue_weakest_first_and_limit(self):
        cards = [Card(f"q{i}", f"answer{i}") for i in range(30)]
        queue = flashdrill.typed_queue(cards, {}, mode="dictation")
        self.assertEqual(len(queue),
                         flashdrill.DICTATION_ROUND_SIZE)


class ShortcutTests(unittest.TestCase):
    def action(self, key, **kw):
        return flashdrill.shortcut_action(key, **kw)

    def test_main_mapping(self):
        self.assertEqual(self.action("?"), "shortcuts")
        self.assertEqual(self.action(" "), "reveal")
        self.assertEqual(self.action("2"), "grade_2")
        self.assertEqual(self.action("n"), "next")
        self.assertEqual(self.action("Right"), "next")
        self.assertEqual(self.action("h"), "hint")
        self.assertEqual(self.action("f"), "favorite")
        self.assertEqual(self.action("r"), "read_aloud")
        self.assertEqual(self.action("R", shift=True),
                         "read_slow")
        self.assertEqual(self.action("["), "scope_prev")
        self.assertEqual(self.action("k"), "mistakes")
        self.assertEqual(self.action("*"), "starred")
        # v3.10.74: removed modes no longer resolve.
        self.assertIsNone(self.action("d"))
        self.assertEqual(self.action("T", shift=True), "theme")
        self.assertEqual(self.action("L", shift=True),
                         "language")
        self.assertEqual(self.action("z", ctrl=True), "undo")
        self.assertEqual(self.action("n", ctrl=True), "new_card")
        self.assertEqual(self.action("/", ctrl=True), "shortcuts")
        self.assertEqual(self.action("Escape"), "close")

    def test_options_visible_remaps_digits_and_letters(self):
        self.assertEqual(
            self.action("b", options_visible=True), "option_1")
        self.assertEqual(
            self.action("3", options_visible=True), "option_2")

    def test_typing_pauses_single_keys(self):
        self.assertIsNone(self.action("d", typing=True))
        self.assertIsNone(self.action(" ", typing=True))
        # v3.10.12: Ctrl+Z while typing is text undo
        self.assertIsNone(self.action("z", ctrl=True,
                                      typing=True))
        self.assertEqual(self.action("Escape", typing=True),
                         "close")

    def test_alt_never_triggers(self):
        self.assertIsNone(self.action("d", alt=True))
        self.assertIsNone(self.action("z", ctrl=True, alt=True))

    def test_every_shortcut_has_bilingual_label(self):
        for action, _keys in flashdrill.KEYBOARD_SHORTCUTS:
            key = f"shortcut_{action}"
            self.assertIn(key, app.STRINGS["zh"], key)
            self.assertIn(key, app.STRINGS["en"], key)


class DesktopWiringTests(unittest.TestCase):
    def test_tts_rate_per_platform(self):
        which = lambda name: "/usr/bin/" + name
        argv, env = app.tts_command(
            "hello", "en", platform="win32", which=which,
            rate=0.65)
        self.assertIn("CARDMARK_TTS_RATE", env)
        self.assertLess(int(env["CARDMARK_TTS_RATE"]), 0)
        argv, _env = app.tts_command(
            "hello", "en", platform="darwin", which=which,
            rate=0.65)
        self.assertIn("-r", argv)
        self.assertLess(int(argv[argv.index("-r") + 1]), 175)
        argv, _env = app.tts_command(
            "hello", "en", platform="linux", which=which,
            rate=0.65)
        self.assertTrue(argv)

    def test_dictation_and_shortcut_wiring(self):
        src = read("flashdrill_app.py")
        for token in ("dictation", "_open_shortcuts",
                      "_on_shortcut_key", "shortcut_action",
                      "DICTATION_SLOW_RATE", "dictation_no_tts",
                      "takefocus=1", "<FocusIn>"):
            self.assertIn(token, src)
        for lang in ("zh", "en"):
            for key in ("dictation", "dictation_replay",
                        "dictation_slow", "dictation_hint_btn",
                        "dictation_no_tts", "shortcuts_title"):
                self.assertIn(key, app.STRINGS[lang])


class MobileWiringTests(unittest.TestCase):
    def test_dictation_shortcuts_a11y(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        for token in ("dictationPlan", "dictationHint",
                      "cleanSpeechRate", "shortcutAction",
                      "KEYBOARD_SHORTCUTS", "speakDictation",
                      "DICTATION_SLOW_RATE", "undoGrade",
                      "dictationNoTts", "shortcuts-sheet"):
            self.assertIn(token, js)
        for token in ('id="typed-slow"', 'id="typed-hint"',
                      'id="shortcuts-sheet"',
                      'role="progressbar"', "data-i18n-aria",
                      'aria-live="polite"'):
            self.assertIn(token, html)
        # Toggle mode tiles expose aria-pressed and JS keeps it
        # in sync with .on (dictation included); the card itself
        # is never a toggle (tap does not reveal).
        self.assertIn('id="learn-mode" class="mode-tile" '
                      'aria-pressed="false"', html)
        self.assertIn('MODE_TILE_NODES.forEach((b) => {', js)
        self.assertIn('setAttr(b, "aria-pressed", String(on))', js)
        card_tag = html.split('<article id="card"')[1].split(">")[0]
        self.assertNotIn("aria-pressed", card_tag)
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn(".shortcut-key", css)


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
        self.assertLess(changelog.index("## [3.6.2]"),
                        changelog.index("## [3.6.1]"))
        self.assertIn("聽寫模式", changelog)
        readme = read("README.md")
        # v3.10.400: Dictation mode was deleted from the app;
        # README no longer advertises it (history in CHANGELOG).
        self.assertNotIn("Dictation (v3.6.2)", readme)
        self.assertNotIn("聽寫模式（v3.6.2）", readme)
        self.assertIn("Mistake book (v3.6.1)", readme)
        for workflow in ("build-exe.yml", "build-apk.yml"):
            text = read(".github", "workflows", workflow)
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed


if __name__ == "__main__":
    unittest.main()
