"""v3.8.3 core polish: interaction parity & micro-polish.

Keyboard rulebook unified with mobile v3.8.2 (fullwidth keys,
IME composition owns the keyboard, key-repeat ignored,
Shift+letter / Ctrl+Shift combos do not misfire) — proven by
running mobile/app.js's own ``shortcutAction`` under Node over
the same case table and comparing every result with core
``shortcut_action``, so the ends cannot drift silently.

True bugs fixed here: CSV export/import ate one apostrophe
from a cell starting with exactly two apostrophes before a
formula (``''=x`` -> ``'=x``) and Anki export/import ate the
quote from ``'=x`` outright; a lone surrogate from a JSON
``\\ud800`` escape in a share pack/backup crashed ``Card.id``
hashing, share-code encoding and the stats save; calendar
edges (clock at 0001-01-01 / 9999-12-31, due interval past
the representable range) OverflowError'd out of streak /
heatmap / SM-2 / forecast; and a damaged share code leaked
raw English ``UnicodeDecodeError`` / ``binascii.Error``
instead of the bilingual damaged-code message.
"""
import json
import shutil
import subprocess
import time
import unittest
from datetime import date
from pathlib import Path

import flashdrill
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent


def assert_fast(case, label, ceiling, fn):
    start = time.perf_counter()
    result = fn()
    elapsed = time.perf_counter() - start
    case.assertLess(
        elapsed, ceiling,
        f"{label} took {elapsed:.2f}s (ceiling {ceiling}s)")
    return result


class KeyboardParityTests(unittest.TestCase):
    """Core shortcut_action == mobile shortcutAction, case by
    case, executed against the real mobile/app.js."""

    KEYS = [
        "?", " ", "Space", "spacebar", "1", "2", "3", "4", "5",
        "a", "b", "c", "d", "e", "n", "N", "h", "f", "r", "R",
        "t", "T", "l", "L", "k", "w", "s", "x", "g", "v", "y",
        "i", "z", "u", "[", "]", "*", "/", "Escape", "esc",
        "ArrowRight", "right", "Enter", "", "ab", "F1",
        # Fullwidth twins from a Chinese IME/keyboard.
        "１", "２", "３", "４", "ａ", "ｂ", "ｃ", "ｄ", "Ｎ",
        "ｎ", "／", "？", "＊", "［", "］", "　", "Ｒ", "Ｔ",
        "ｚ", "ｆ",
    ]
    OPTS = [
        {}, {"shift": True}, {"ctrl": True}, {"meta": True},
        {"ctrl": True, "shift": True},
        {"meta": True, "shift": True},
        {"alt": True}, {"ctrl": True, "alt": True},
        {"typing": True}, {"ctrl": True, "typing": True},
        {"options_visible": True},
        {"shift": True, "options_visible": True},
        {"composing": True}, {"repeat": True},
        {"composing": True, "ctrl": True},
        {"repeat": True, "typing": True},
    ]

    def test_core_matches_mobile_every_case(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available for mobile parity")
        cases = [{"key": key, "opts": opts}
                 for key in self.KEYS for opts in self.OPTS]
        script = (
            "const m = require(process.argv[1]);"
            "const fs = require('node:fs');"
            "const cases = JSON.parse(fs.readFileSync(0, 'utf8'));"
            "const out = cases.map((c) => {"
            "  const o = Object.assign({}, c.opts);"
            "  if ('options_visible' in o) {"
            "    o.optionsVisible = o.options_visible;"
            "    delete o.options_visible; }"
            "  return m.shortcutAction(c.key, o); });"
            "process.stdout.write(JSON.stringify(out));")
        proc = subprocess.run(
            [node, "-e", script, str(ROOT / "mobile" / "app.js")],
            input=json.dumps(cases), capture_output=True,
            text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        mobile = json.loads(proc.stdout)
        self.assertEqual(len(mobile), len(cases))
        for case, expected in zip(cases, mobile):
            got = flashdrill.shortcut_action(
                case["key"], **case["opts"])
            self.assertEqual(
                got, expected,
                f"key={case['key']!r} opts={case['opts']}")

    def test_rulebook_spot_checks(self):
        action = flashdrill.shortcut_action
        # IME composition owns every key, Esc included.
        self.assertIsNone(action("Escape", composing=True))
        self.assertIsNone(action("n", composing=True))
        self.assertIsNone(action("z", ctrl=True, composing=True))
        # One physical press is one action.
        self.assertIsNone(action(" ", repeat=True))
        self.assertIsNone(action("1", repeat=True))
        self.assertIsNone(action("Escape", repeat=True))
        # Fullwidth resolves like ASCII.
        self.assertEqual(action("１"), "grade_1")
        self.assertEqual(action("４", options_visible=True),
                         "option_3")
        self.assertEqual(action("ａ", options_visible=True),
                         "option_0")
        self.assertEqual(action("　"), "reveal")
        self.assertEqual(action("／"), "search")
        self.assertEqual(action("？"), "shortcuts")
        # Shift+letter is not the plain shortcut; the listed
        # Shift combos and Shift symbols still work, and Caps
        # Lock (shift=False, uppercase key) still resolves.
        self.assertIsNone(action("N", shift=True))
        self.assertIsNone(action("A", shift=True,
                                 options_visible=True))
        self.assertEqual(action("R", shift=True), "read_slow")
        self.assertEqual(action("?", shift=True), "shortcuts")
        self.assertEqual(action("*", shift=True), "starred")
        self.assertEqual(action("N"), "next")
        # Ctrl+Shift belongs to the browser/OS, except the
        # literal Ctrl+Shift+/ shape mobile accepts.
        self.assertIsNone(action("Z", ctrl=True, shift=True))
        self.assertIsNone(action("N", ctrl=True, shift=True))
        self.assertIsNone(action("F", meta=True, shift=True))
        self.assertEqual(action("/", ctrl=True, shift=True),
                         "shortcuts")
        self.assertEqual(action("z", ctrl=True), "undo")


class FormulaApostropheRoundTripTests(unittest.TestCase):
    SAMPLES = ["=x", "'=x", "''=x", "'''=x", "''''=x",
               "+x", "'+x", "''+x", "@x", "'@x", "''@x",
               "' @x", "'' @x", "' =x", "-5", "'-5", "''-5",
               "=SUM(A1:A2)", "'=SUM(A1:A2)"]

    def test_csv_round_trips_exactly(self):
        for sample in self.SAMPLES:
            with self.subTest(sample=sample):
                card = Card(sample, sample, hint=sample)
                back, warnings = flashdrill.parse_import_text(
                    flashdrill.export_cards([card], "csv"), "csv")
                self.assertEqual(warnings, [])
                self.assertEqual(back[0].question, sample)
                self.assertEqual(back[0].answer, sample)
                self.assertEqual(back[0].hint, sample)

    def test_anki_round_trips_exactly(self):
        for sample in self.SAMPLES:
            with self.subTest(sample=sample):
                card = Card(sample, sample)
                back, warnings = flashdrill.parse_import_text(
                    flashdrill.export_cards([card], "anki"),
                    "anki")
                self.assertEqual(warnings, [])
                self.assertEqual(back[0].question, sample)
                self.assertEqual(back[0].answer, sample)

    def test_csv_still_formula_escapes_for_spreadsheets(self):
        exported = flashdrill.export_cards(
            [Card("=SUM(A1:A2)", "a")], "csv")
        self.assertIn("'=SUM(A1:A2)", exported)
        exported = flashdrill.export_cards(
            [Card("''=x", "a")], "csv")
        self.assertIn("'''=x", exported)

    def test_anki_quote_rides_as_entity(self):
        exported = flashdrill.export_cards(
            [Card("'=x", "a")], "anki")
        self.assertIn("&#39;=x", exported)


class LoneSurrogateTests(unittest.TestCase):
    def test_card_construction_heals(self):
        card = Card("q\ud800", "a\udcff", tags=["t\ud800"],
                    hint="h\ud800", source="s\ud800")
        for text in (card.question, card.answer, card.hint,
                     card.source, card.tags[0]):
            text.encode("utf-8")  # must not raise
            self.assertIn("\ufffd", text)
        self.assertTrue(card.id)

    def test_share_pack_json_surrogate_heals(self):
        parsed = flashdrill.parse_share_pack(
            '{"app":"cardmark","kind":"cardmark-share",'
            '"share_version":1,'
            '"cards":[{"question":"\\ud800q","answer":"a"}]}')
        card = parsed["cards"][0]
        self.assertEqual(card.question, "\ufffdq")
        self.assertTrue(card.id)
        # And the healed card re-exports as a working code.
        code = flashdrill.encode_share_code(
            flashdrill.make_share_pack([card]))
        back = flashdrill.decode_share_code(code)
        self.assertEqual(back["cards"][0].question, "\ufffdq")

    def test_encode_share_code_heals_hand_built_pack(self):
        pack = flashdrill.make_share_pack([Card("q", "a")])
        pack["name"] = "bad\ud800name"
        code = flashdrill.encode_share_code(pack)
        back = flashdrill.decode_share_code(code)
        self.assertEqual(back["name"], "bad\ufffdname")

    def test_post_construction_mutation_id_survives(self):
        card = Card("q", "a")
        _ = card.id
        card.question = "q\ud800"
        self.assertTrue(card.id)
        self.assertNotEqual(card.id, Card("q\ufffd", "a").id)

    def test_valid_astral_text_untouched(self):
        card = Card("貓 😀", "答え")
        self.assertEqual(card.question, "貓 😀")
        self.assertEqual(flashdrill._scalar_text("😀"), "😀")


class CalendarEdgeTests(unittest.TestCase):
    def test_streak_at_date_min(self):
        self.assertEqual(
            flashdrill.study_streak_days({}, date.min), 0)
        self.assertEqual(flashdrill.study_streak_days(
            {"0001-01-01": {"reviewed": 1}}, date.min), 1)
        self.assertEqual(flashdrill.study_streak_days(
            {"0001-01-01": {"reviewed": 1},
             "0001-01-02": {"reviewed": 1}}, date(1, 1, 2)), 2)

    def test_last_n_days_and_heatmap_at_edges(self):
        days = flashdrill.last_n_days({}, 7, date.min)
        self.assertEqual(len(days), 7)
        self.assertTrue(days[-1]["is_today"])
        self.assertEqual(days[-1]["date"], "0001-01-01")
        days = flashdrill.last_n_days({}, 7, date.max)
        self.assertEqual(days[-1]["date"], "9999-12-31")
        self.assertEqual(
            len(flashdrill.heatmap_data({}, 12, date.min)), 84)
        self.assertEqual(
            len(flashdrill.heatmap_data({}, 12, date.max)), 84)

    def test_sm2_due_clamps_at_date_max(self):
        rec = flashdrill.sm2_update({}, 1, date.max)
        self.assertEqual(rec["due"], "9999-12-31")
        rec = flashdrill.sm2_update(
            {"reps": 5, "interval": 36500, "ease": 2.5},
            4, date(9999, 12, 25))
        self.assertEqual(rec["due"], "9999-12-31")
        # Ordinary scheduling is unchanged.
        rec = flashdrill.sm2_update({}, 3, date(2026, 12, 27))
        self.assertEqual(rec["due"], "2026-12-28")

    def test_forecast_and_today_at_edges(self):
        cards = [Card("q", "a"), Card("q2", "a2")]
        stats = {cards[0].id: {
            "right": 1, "wrong": 0, "reps": 1, "interval": 1,
            "due": "9999-12-31", "last_reviewed": "9999-12-30"}}
        plan = {"target_date": "9999-12-31",
                "daily_new": 1, "daily_review": 1}
        info = flashdrill.study_plan_forecast(
            cards, stats, {}, plan, today=date.max)
        self.assertEqual(info["projected_finish"], "9999-12-31")
        self.assertTrue(all(
            row["date"] <= "9999-12-31"
            for row in info["forecast"]))
        today = flashdrill.today_recommendation(
            cards, {}, today=date.min)
        self.assertEqual(today["total"], 2)


class DamagedShareCodeTests(unittest.TestCase):
    def setUp(self):
        self.code = flashdrill.encode_share_code(
            flashdrill.make_share_pack([Card("q", "a")]))

    def assert_bilingual_damaged(self, text):
        with self.assertRaises(ValueError) as caught:
            flashdrill.decode_share_code(text)
        # Exactly ValueError, not a leaked library subclass,
        # and the message carries the Chinese explanation.
        self.assertIs(type(caught.exception), ValueError)
        self.assertTrue(any(
            "\u4e00" <= ch <= "\u9fff"
            for ch in str(caught.exception)))

    def test_appended_junk(self):
        self.assert_bilingual_damaged(self.code + "extra")
        self.assert_bilingual_damaged(self.code + "AA")

    def test_truncated(self):
        self.assert_bilingual_damaged(self.code[:-3])
        self.assert_bilingual_damaged("CM1.a")

    def test_real_code_still_decodes_in_prose(self):
        back = flashdrill.decode_share_code(
            f"here you go {self.code} enjoy")
        self.assertEqual(back["cards"][0].question, "q")


class HotPathTests(unittest.TestCase):
    def test_typed_normalize_plain_fast_path_equivalent(self):
        cases = {
            "Hello World 123": "hello world 123",
            "  spaced   out ": "spaced out",
            "": "", "   ": "",
            "don't": "dont", "well-known": "well known",
            "C++": "c++", "3.14": "3.14", "-5": "-5",
            "ＡＢＣ": "abc", "x²": "x^2", "中文 測試": "中文 測試",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(
                    flashdrill.normalize_typed_answer(source),
                    expected)

    def test_large_deck_sweeps_stay_fast(self):
        cards = [Card(f"question {i} word",
                      f"answer {i} term")
                 for i in range(20000)]
        counts = assert_fast(
            self, "test_kind_counts cold 20k", 2.0,
            lambda: flashdrill.test_kind_counts(cards))
        self.assertEqual(counts["choice"], 20000)
        assert_fast(
            self, "test_kind_counts warm 20k", 1.0,
            lambda: flashdrill.test_kind_counts(cards))
        stats = {c.id: {"reps": 1, "right": 1, "wrong": 1,
                        "due": "2026-12-01",
                        "recent_results": [0, 1],
                        "last_reviewed": "2026-12-20"}
                 for c in cards}
        assert_fast(
            self, "today_recommendation 20k", 2.0,
            lambda: flashdrill.today_recommendation(cards, stats))
        assert_fast(
            self, "dashboard_stats 20k", 2.0,
            lambda: flashdrill.dashboard_stats(cards, stats))


if __name__ == "__main__":
    unittest.main()
