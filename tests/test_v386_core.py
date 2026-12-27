"""v3.8.6 core: bilingual copy sweep + README alignment.

Copy fixes: printable HTML printed "Question / Question" in
English mode; hint_for leaked the full answer when a tag was
(or contained) it; stats_report / CLI info lines / run_drill
prompts / argparse help were English-only (errors already
bilingual) and the stats title still said Flashdrill; the
--export help omitted the share choice.  README claims
spot-checked against core constants/behaviour below.
"""
import io
import random
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
import tempfile

import flashdrill
from flashdrill import Card

CJK = re.compile(r"[\u4e00-\u9fff]")


def bilingual(case, text):
    case.assertRegex(text, r"[A-Za-z]")
    case.assertRegex(text, CJK)


class PrintableBilingualTests(unittest.TestCase):
    def test_headers_both_languages_every_locale(self):
        for lang in ("zh", "en", "zh-Hant", "EN-us", "junk", None):
            html = flashdrill.printable_html(
                [Card("q", "a")], language=lang)
            self.assertIn("題目 / Question", html, lang)
            self.assertIn("答案 / Answer", html, lang)
            self.assertNotIn("Question / Question", html, lang)
            self.assertNotIn("Answer / Answer", html, lang)


class HintLeakTests(unittest.TestCase):
    def test_tag_equal_to_answer_never_leaks(self):
        hint = flashdrill.hint_for(
            Card("capital?", "Paris", tags=["Paris", "france"]))
        self.assertNotIn("Paris", hint)
        self.assertIn("#france", hint)

    def test_tag_containing_answer_never_leaks(self):
        hint = flashdrill.hint_for(
            Card("q", "巴黎", tags=["巴黎鐵塔", "法國"]))
        self.assertNotIn("巴黎", hint)
        self.assertIn("#法國", hint)

    def test_reverse_generic_hint_is_neutral(self):
        for lang in ("zh", "en"):
            hint = flashdrill.hint_for(
                Card("", "x"), language=lang, reverse=True)
            self.assertNotIn("答案就在", hint)

    def test_hint_fuzz_never_contains_answer(self):
        rng = random.Random(386)
        words = ["Paris", "巴黎", "apple", "蘋果汁", "H2O", "細胞"]
        for _ in range(300):
            answer = rng.choice(words)
            tags = [rng.choice(words + ["x" + answer, "misc"])
                    for _ in range(rng.randrange(4))]
            hint = flashdrill.hint_for(
                Card("q?", answer, tags=tags),
                language=rng.choice(["zh", "en"]))
            self.assertNotIn(answer, hint)


class StatsReportBilingualTests(unittest.TestCase):
    def test_every_line_bilingual_and_cardmark_brand(self):
        cards = [Card("q", "a", tags=["t"])]
        report = flashdrill.stats_report(
            cards, {}, today=date(2026, 12, 27),
            daily={"2026-12-27": {"reviewed": 3}})
        self.assertIn("CardMark statistics", report)
        self.assertNotIn("Flashdrill", report)
        for line in report.splitlines():
            if line.strip() and set(line) != {"="} \
                    and not line.startswith("  #"):
                bilingual(self, line)


class CliBilingualTests(unittest.TestCase):
    def test_help_every_option_bilingual(self):
        help_text = flashdrill.build_parser().format_help()
        bilingual(self, help_text)
        # --export help must name every choice it accepts.
        self.assertIn("share pack", help_text)
        for flag in ("--shuffle", "--due-only", "--mistakes-only",
                     "--import-share", "--study-plan", "--today"):
            line = next(l for l in help_text.splitlines()
                        if flag in l)
            # help text may wrap; check the flag's block instead
            block = help_text[help_text.index(flag):]
            block = block[:block.find("\n  --", 1) + 1 or None]
            bilingual(self, block)

    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = flashdrill.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_info_lines_bilingual(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "d.md"
            deck.write_text("Q: q\nA: a\n", encoding="utf-8")
            stats = Path(tmp) / "s.json"
            for argv in (["--check"], ["--list-tags"],
                         ["--search", "zzz"], ["--stats"]):
                code, out, _ = self.run_main(
                    [str(deck), "--stats-file", str(stats), *argv])
                for line in out.splitlines():
                    if line.strip() and set(line) != {"="}:
                        bilingual(self, line)

    def test_run_drill_prompts_bilingual(self):
        prompts, printed = [], []
        answers = iter(["", "9", "3"])
        flashdrill.run_drill(
            [Card("q", "a", tags=["t"])], {},
            input_fn=lambda p: (prompts.append(p), next(answers))[1],
            print_fn=printed.append)
        for text in prompts:
            bilingual(self, text)
        joined = "\n".join(printed)
        self.assertIn("標籤", joined)
        self.assertIn("請輸入", joined)


class ReadmeAlignmentTests(unittest.TestCase):
    """README numbers vs core (spot check, v3.8.6)."""

    def test_mode_constants_match_readme(self):
        self.assertEqual(flashdrill.LEARN_ROUND_SIZE, 20)
        self.assertEqual(flashdrill.LEARN_TARGET, 2)
        self.assertEqual(flashdrill.MATCH_PAIRS, 6)
        self.assertEqual(flashdrill.LEECH_WRONG_THRESHOLD, 4)
        self.assertEqual(flashdrill.LEECH_EASE_THRESHOLD, 1.6)
        self.assertEqual(flashdrill.SPRINT_DEFAULT_SECONDS, 60)

    def test_heatmap_twelve_weeks_seven_day_bars(self):
        data = flashdrill.statistics_page_data(
            [], {}, {}, today=date(2026, 12, 27)) \
            if hasattr(flashdrill, "statistics_page_data") else None
        heat = flashdrill.heatmap_data({}, today=date(2026, 12, 27))
        self.assertEqual(len(heat), 12 * 7)
        week = flashdrill.last_n_days({}, 7, date(2026, 12, 27))
        self.assertEqual(len(week), 7)
        if data is not None:
            self.assertEqual(len(data["heatmap"]), 12 * 7)

    def test_sm2_first_intervals_1_then_6(self):
        rec = {}
        flashdrill.sm2_update(rec, 3, today=date(2026, 12, 20))
        self.assertEqual(rec["interval"], 1)
        flashdrill.sm2_update(rec, 3, today=date(2026, 12, 21))
        self.assertEqual(rec["interval"], 6)

    def test_mistake_book_two_correct_graduates(self):
        card = Card("q", "a")
        rec = {}
        flashdrill.sm2_update(rec, 1, today=date(2026, 12, 20))
        stats = {card.id: rec}
        self.assertEqual(
            flashdrill.mistake_cards([card], stats), [card])
        flashdrill.sm2_update(rec, 3, today=date(2026, 12, 21))
        flashdrill.sm2_update(rec, 3, today=date(2026, 12, 22))
        self.assertEqual(flashdrill.mistake_cards([card], stats), [])


class BoundaryFuzzTests(unittest.TestCase):
    def test_parsers_never_crash_on_junk(self):
        rng = random.Random(386)
        alphabet = "Q:A:#-*`> \n題目答案提示標籤{}[]()!|\\\"'0123\t,;"
        for _ in range(1500):
            text = "".join(rng.choice(alphabet)
                           for _ in range(rng.randrange(300)))
            flashdrill.parse_text(text)
            flashdrill.parse_quizlet_text(text)
            flashdrill.parse_import_text(
                text, fmt=rng.choice([".csv", ".tsv", None, "junk"]))

    def test_copy_surfaces_heal_junk(self):
        for value in (None, 0, [], {}, float("nan")):
            self.assertIsInstance(
                flashdrill.share_text(value), str)
            self.assertIsInstance(
                flashdrill.hint_for(value), str)
        bilingual(self, flashdrill.share_text(None))
        bilingual(self, flashdrill.stats_report(None, None))


if __name__ == "__main__":
    unittest.main()
