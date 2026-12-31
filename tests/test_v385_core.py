"""v3.8.5 core: speed & scale at 20,000 cards.

Hot paths measured before/after (20,000-card zh/en deck):
startup parse, search, queue build, grading write, stats,
export, dedupe, exam paper.  Fixes: bounded-heap top-k
instead of full sorts (Learn/Typed/mistake/today), sampled
batches instead of whole-pool scans/shuffles (Match, test
paper, Blocks/Sprint spawn), cached derived text where
eligibility recomputed it (Blocks/Match), a Unicode plain
fast path so Chinese cards stop paying the per-char typed
scanner, one-pass stats/deck/folder/achievement sweeps, a
content-hash stats payload cache + compact grading writes,
and one-pass deck-text delete/tag rebuilds.

True bugs fixed here: bulk delete could eat the card after
an adjacent deleted pair (blank-collapse shifted indices
into the next span); a control-only card side read as
usable although speech empties it; stats_report counted a
bare-string tags field as its characters; deck_summaries
crashed on a junk-typed source; a true/false statement
could display exactly the correct answer when the correct
side was a Markdown link.
"""
import json
import random
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

import flashdrill
from flashdrill import Card

TODAY = date(2026, 12, 27)


def deck(n, **kw):
    return [Card(f"word{i} 單字{i}", f"meaning{i} 意思{i}",
                 tags=[f"tag{i % 100}"], **kw)
            for i in range(n)]


def stats_for(cards):
    stats = {}
    for i, card in enumerate(cards):
        stats[card.id] = {
            "right": i % 7, "wrong": i % 3, "reps": i % 5,
            "ease": 2.5 - (i % 10) * 0.05, "interval": i % 30,
            "due": (TODAY - timedelta(days=i % 10 - 5)).isoformat(),
            "last_reviewed": "2026-12-20",
            "favorite": i % 17 == 0,
            "recent_results": [1, 0, 1] if i % 4 == 0 else [1, 1],
            "last_wrong": "2026-12-26", "question": card.question}
    return stats


class TypedFastPathTests(unittest.TestCase):
    def test_unicode_plain_and_edges(self):
        cases = {
            "單字 意思": "單字 意思",
            "蘋果": "蘋果",
            "カタカナ": "カタカナ",
            "한국어": "한국어",
            "İ": "i",               # casefold grows a combining dot
            "x²": "x^2",            # superscript still expands
            "Ｈ２Ｏ": "h2o",         # full-width still folds
            "ﬁle": "file",          # ligature still folds
            "½": "1/2",
            "don't": "dont",
            "well-known": "well known",
            "3.14": "3.14",
            "C++": "c++",
            "玉山 3,952": "玉山 3952",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(
                    flashdrill.normalize_typed_answer(raw), expected)

    def test_normalize_answer_plain(self):
        self.assertEqual(flashdrill.normalize_answer("單字 意思"),
                         "單字 意思")
        self.assertEqual(flashdrill.normalize_answer("İ"), "i")
        self.assertEqual(
            flashdrill.normalize_answer("![x](a.jpg) Word"), "word")


class QueueTopKTests(unittest.TestCase):
    def test_learn_queue_prefix_of_full(self):
        cards = deck(300)
        stats = stats_for(cards)
        full = flashdrill.learn_queue(cards, stats, limit=300,
                                      today=TODAY)
        top = flashdrill.learn_queue(cards, stats, limit=20,
                                     today=TODAY)
        self.assertEqual(top, full[:20])
        self.assertEqual(
            flashdrill.learn_queue(cards, stats, limit=0,
                                   today=TODAY), [])

    def test_typed_queue_matches_full_scan(self):
        cards = deck(300)
        # Every third card is too long to type: the queue must
        # scan past ineligible cards, widening its top-k.
        for i in range(0, 300, 3):
            cards[i].answer = "x" * 200
        stats = stats_for(cards)
        full = flashdrill.learn_queue(cards, stats, limit=300,
                                      today=TODAY)
        expected = [c for c in full
                    if flashdrill._typed_eligible(c, "write")][:20]
        self.assertEqual(
            flashdrill.typed_queue(cards, stats, today=TODAY),
            expected)

    def test_mistake_ranked_limit_prefix(self):
        cards = deck(200)
        stats = stats_for(cards)
        full = flashdrill.mistake_cards(cards, stats)
        top, total = flashdrill._mistake_ranked(cards, stats,
                                                limit=10)
        self.assertEqual(top, full[:10])
        self.assertEqual(total, len(full))

    def test_control_only_side_sits_out(self):
        cards = [Card("\x00\x01", "answer"),
                 Card("question", "\x02\x03"),
                 Card("real", "card")]
        queue = flashdrill.learn_queue(cards, {}, today=TODAY)
        self.assertEqual([c.question for c in queue], ["real"])

    def test_today_recommendation_counts_and_exclusion(self):
        cards = deck(400)
        stats = stats_for(cards)
        info = flashdrill.today_recommendation(
            cards, stats, {}, None, today=TODAY)
        mistakes = flashdrill.mistake_cards(cards, stats)
        self.assertEqual(info["available_mistakes"], len(mistakes))
        self.assertEqual(info["total"], 50)
        self.assertFalse(info["plan_active"])
        again = flashdrill.today_recommendation(
            cards, stats, {}, None, today=TODAY)
        self.assertEqual([c.id for c in info["cards"]],
                         [c.id for c in again["cards"]])
        picked = {c.id for c in info["cards"]}
        self.assertEqual(len(picked), 50)

    def test_today_with_plan_still_works(self):
        cards = deck(100)
        stats = stats_for(cards)
        info = flashdrill.today_recommendation(
            cards, stats, {}, {"daily_new": 5, "daily_review": 10},
            today=TODAY)
        self.assertTrue(info["plan_active"])
        self.assertLessEqual(info["total"], 200)


class EligibilityCacheTests(unittest.TestCase):
    def test_blocks_eligible_and_mutation(self):
        card = Card("apple 蘋果", "fruit 水果")
        self.assertTrue(flashdrill.blocks_eligible(card))
        card.answer = "apple 蘋果"  # now question == answer
        self.assertFalse(flashdrill.blocks_eligible(card))
        card.answer = "x" * 100
        self.assertFalse(flashdrill.blocks_eligible(card))

    def test_match_board_large_and_small(self):
        board = flashdrill.match_board(deck(5000),
                                       rng=random.Random(1))
        self.assertEqual(board["pairs"], flashdrill.MATCH_PAIRS)
        texts = [flashdrill.normalize_answer(t["text"])
                 for t in board["tiles"]]
        self.assertEqual(len(set(texts)), len(texts))
        small = [Card("q1", "same"), Card("q2", "same"),
                 Card("same", "a4"), Card("q5", "a5")]
        board = flashdrill.match_board(small, rng=random.Random(0))
        self.assertEqual(board["pairs"], 2)

    def test_game_spawn_large_pool_no_repeat(self):
        game = flashdrill.SprintGame(deck(1000),
                                     rng=random.Random(2))
        seen = [game.current.id]
        for _ in range(20):
            game.skip()
            seen.append(game.current.id)
        for first, second in zip(seen, seen[1:]):
            self.assertNotEqual(first, second)


class StatsSweepTests(unittest.TestCase):
    def test_stats_report_numbers_and_string_tags(self):
        cards = deck(50)
        stats = stats_for(cards)
        report = flashdrill.stats_report(cards, stats, TODAY, {})
        self.assertIn("Cards:          50", report)
        odd = Card("q", "a")
        odd.tags = "solo"  # post-construction mutation
        report = flashdrill.stats_report([odd], {}, TODAY)
        self.assertIn("#solo: 1", report)
        self.assertNotIn("#s: 1", report)

    def test_deck_summaries_mastery_and_junk_source(self):
        cards = deck(60)
        for card in cards:
            card.source = "decks/a.md"
        stats = stats_for(cards)
        (summary,) = flashdrill.deck_summaries(cards, stats, TODAY)
        self.assertEqual(summary["cards"], 60)
        self.assertEqual(summary["mastery"],
                         flashdrill.mastery_summary(cards, stats))
        cards[0].source = 12345  # junk mutation must not crash
        summaries = flashdrill.deck_summaries(cards, stats, TODAY)
        self.assertEqual(sum(s["cards"] for s in summaries), 60)

    def test_folder_summaries(self):
        cards = deck(100)
        stats = stats_for(cards)
        decks = [{"key": "a", "cards": cards[:60]},
                 {"key": "b", "cards": cards[40:]}]
        folders = [{"id": "f1", "name": "F", "decks": ["a", "b"]}]
        (summary,) = flashdrill.folder_summaries(
            folders, decks, stats, TODAY)
        self.assertEqual(summary["cards"], 100)  # deduped merge
        self.assertEqual(summary["mastery"]["total"], 100)
        self.assertEqual(summary["deck_count"], 2)

    def test_achievement_and_mastery_counts(self):
        cards = deck(80)
        stats = stats_for(cards)
        badges = flashdrill.achievement_badges(cards, stats, {})
        self.assertEqual(len(badges),
                         len(flashdrill.ACHIEVEMENT_BADGES))
        summary = flashdrill.mastery_summary(cards, stats)
        self.assertEqual(summary["total"], 80)
        self.assertEqual(summary["unseen"] + summary["learning"]
                         + summary["mastered"], 80)

    def test_sort_orders(self):
        cards = deck(30)
        stats = stats_for(cards)
        self.assertEqual(
            flashdrill.sort_cards(cards, stats, "added"),
            cards[::-1])
        by_acc = flashdrill.sort_cards(cards, stats, "accuracy")
        self.assertEqual({c.id for c in by_acc},
                         {c.id for c in cards})
        by_due = flashdrill.sort_cards(cards, stats, "due",
                                       today=TODAY)
        self.assertEqual(len(by_due), 30)


class DeckTextEditTests(unittest.TestCase):
    TEXT = ("Q: q0 {{a0}}\n\n\n## q1\n\na1\n\n"
            "Q: q2\nA: a2\n\nQ: q3\nA: a3\n")

    def test_delete_adjacent_pair_keeps_next_card(self):
        # Regression: deleting q0+q1 used to eat "Q: q2" too,
        # leaving an orphan "A: a2".
        cards, _ = flashdrill.parse_text(self.TEXT)
        out = flashdrill.delete_cards_from_text(self.TEXT,
                                                cards[:2])
        remaining, _ = flashdrill.parse_text(out)
        self.assertEqual([c.question for c in remaining],
                         ["q2", "q3"])
        self.assertIn("Q: q2", out)

    def test_add_tags_and_replace_fast_and_stale_line(self):
        cards, _ = flashdrill.parse_text(self.TEXT)
        out = flashdrill.add_tags_in_text(self.TEXT, [cards[2]],
                                          ["newtag"])
        self.assertIn("newtag", out)
        out = flashdrill.replace_card_in_text(
            self.TEXT, cards[2], "q2-new", "a2-new")
        self.assertIn("q2-new", out)
        # Stale line number: full-parse fallback still finds it.
        stale = Card(cards[3].question, cards[3].answer, line=1)
        out = flashdrill.replace_card_in_text(
            self.TEXT, stale, "q3-new", "a3-new")
        self.assertIn("q3-new", out)
        self.assertIn("Q: q2", out)


class ExamScaleTests(unittest.TestCase):
    def test_build_test_paper_large(self):
        cards = deck(3000)
        paper = flashdrill.build_test_paper(
            cards, 20, rng=random.Random(4))
        self.assertEqual(len(paper), 20)
        for item in paper:
            if item["kind"] in ("choice", "matching"):
                self.assertEqual(
                    len(set(item["options"])),
                    len(item["options"]))
                self.assertEqual(
                    item["options"][item["correct_index"]],
                    item["correct"])
            if item["kind"] == "truefalse" and not item["is_true"]:
                self.assertNotEqual(
                    flashdrill.normalize_answer(item["statement"]),
                    flashdrill.normalize_answer(item["correct"]))

    def test_truefalse_statement_not_correct_display(self):
        cards = [Card("capital", "[Paris](https://example.com)"),
                 Card("other", "Paris"),
                 Card("third", "London")]
        for seed in range(20):
            paper = flashdrill.build_test_paper(
                cards, 3, kinds=["truefalse"],
                rng=random.Random(seed))
            for item in paper:
                if not item["is_true"]:
                    self.assertNotEqual(
                        flashdrill.normalize_answer(
                            item["statement"]),
                        flashdrill.normalize_answer(
                            item["correct"]))

    def test_kind_counts_sampled_index_exact(self):
        cards = deck(2000)
        counts = flashdrill.test_kind_counts(cards)
        self.assertEqual(counts["choice"], 2000)
        self.assertEqual(counts["truefalse"], 2000)
        same = [Card(f"q{i}", "same") for i in range(2000)]
        counts = flashdrill.test_kind_counts(same)
        self.assertEqual(counts["choice"], 0)


class StatsFileTests(unittest.TestCase):
    def test_save_load_compact_and_cache(self):
        cards = deck(30)
        stats = stats_for(cards)
        daily = {"2026-12-27": {"reviewed": 3, "correct": 2}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            flashdrill.save_stats(stats, path, daily)
            loaded = flashdrill.load_stats(path)
            self.assertEqual(len(loaded), 30)
            self.assertEqual(flashdrill.load_daily(path), daily)
            # External same-size edit must be seen (content
            # hash key, not mtime/size).
            raw = path.read_text(encoding="utf-8")
            edited = raw.replace('"reviewed":3', '"reviewed":9')
            self.assertEqual(len(edited), len(raw))
            path.write_text(edited, encoding="utf-8")
            self.assertEqual(
                flashdrill.load_daily(path)["2026-12-27"]
                ["reviewed"], 9)
            # Daily preserved when daily=None.
            flashdrill.save_stats(loaded, path)
            self.assertEqual(
                flashdrill.load_daily(path)["2026-12-27"]
                ["reviewed"], 9)

    def test_corrupt_payload_not_cached(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            path.write_bytes(b"{not json")
            self.assertEqual(flashdrill.load_stats(path), {})
            backups = list(Path(tmp).glob("*.corrupt-*"))
            self.assertEqual(len(backups), 1)
            backups[0].unlink()
            self.assertEqual(flashdrill.load_stats(path), {})
            self.assertEqual(
                len(list(Path(tmp).glob("*.corrupt-*"))), 1)

    def test_clean_record_fixes_and_cache_mutation(self):
        rec = {"right": 1, "wrong": 0, "reps": 1, "interval": 1,
               "ease": 2.5, "due": "", "favorite": False,
               "recent_results": [1], "question": "q"}
        cleaned = flashdrill._clean_record(rec)
        self.assertEqual(cleaned["due"], None)
        self.assertNotIn("favorite", cleaned)
        cleaned["right"] = 99
        cleaned["recent_results"].append(0)
        again = flashdrill._clean_record(rec)
        self.assertEqual(again["right"], 1)
        self.assertEqual(again["recent_results"], [1])
        rec["right"] = 2
        self.assertEqual(flashdrill._clean_record(rec)["right"], 2)


class ExportShareTests(unittest.TestCase):
    def test_export_tags_dedupe_and_formula(self):
        card = Card("=SUM(A1)", "a", tags=["x"] * 50 + ["My Tag"])
        csv_text = flashdrill.export_cards([card], "csv")
        self.assertIn("'=SUM(A1)", csv_text)
        self.assertIn("x;My_Tag", csv_text)
        anki = flashdrill.export_cards(
            [Card("plain", "text", tags=["t"])], "anki")
        self.assertEqual(anki, "#separator:tab\n#html:true\nplain\ttext\tt\n")

    def test_share_pack_cap_counts(self):
        cards = deck(flashdrill.SHARE_MAX_CARDS + 5)
        cards.append(Card("", "blank-side"))
        pack = flashdrill.make_share_pack(cards, "big")
        self.assertEqual(pack["card_count"],
                         flashdrill.SHARE_MAX_CARDS)
        self.assertEqual(pack["dropped_cards"], 6)
        many_tags = Card("q", "a",
                         tags=[f"t{i}" for i in range(500)])
        pack = flashdrill.make_share_pack([many_tags])
        self.assertEqual(len(pack["cards"][0]["tags"]), 32)
        self.assertTrue(pack["truncated"])

    def test_markdown_plain_fast_path(self):
        self.assertEqual(flashdrill.markdown_to_html("單字 意思"),
                         "單字 意思")
        self.assertEqual(flashdrill.markdown_to_html("a\n\nb"),
                         "a<br><br>b")
        self.assertEqual(flashdrill.markdown_to_html("a<b & c>"),
                         "a&lt;b &amp; c&gt;")
        self.assertIn("<strong>bold</strong>",
                      flashdrill.markdown_to_html("**bold**"))
        self.assertIn("<li>• item</li>",
                      flashdrill.markdown_to_html("- item"))
        # Blank-line flood stays linear (a \s* dirty check
        # once backtracked across newlines quadratically).
        start = time.perf_counter()
        out = flashdrill.markdown_to_html("\n" * 100000)
        self.assertLess(time.perf_counter() - start, 2.0)
        self.assertEqual(len(out), 400000)


class ImportScaleTests(unittest.TestCase):
    def test_import_dedupe_against_existing(self):
        existing = deck(100)
        text = "\n".join(
            [f"word{i} 單字{i}\tnew{i}" for i in range(50)]
            + [f"fresh{i}\tans{i}" for i in range(50)])
        cards, warnings = flashdrill.parse_import_text(
            text, existing=existing)
        self.assertEqual(len(cards), 50)
        self.assertTrue(any("duplicate" in w for w in warnings))

    def test_study_plan_target_counts(self):
        cards = deck(100)
        stats = stats_for(cards)
        info = flashdrill.study_plan_forecast(
            cards, stats, {},
            {"target_date": "2026-12-31", "daily_new": 5,
             "daily_review": 10}, today=TODAY)
        self.assertEqual(
            info["due_before_target"] + info["beyond_target"],
            100 - info["unseen"])


class ScalePerfTests(unittest.TestCase):
    """20,000-card hot paths with loose thresholds.

    Thresholds are several times the measured local times so
    a loaded CI machine does not flake, while an O(n^2) or
    whole-pool-per-item regression (seconds) still fails.
    """

    @classmethod
    def setUpClass(cls):
        lines = ["# Big"]
        for i in range(20000):
            lines += [f"Q: word{i} 單字{i} topic{i % 50}",
                      f"A: meaning{i} 意思{i}",
                      f"Tags: tag{i % 100}, level{i % 5}", ""]
        cls.text = "\n".join(lines)
        cls.cards, _ = flashdrill.parse_text(cls.text, "big.md")
        cls.stats = stats_for(cls.cards)
        cls.daily = {(TODAY - timedelta(days=d)).isoformat():
                     {"reviewed": 50, "correct": 40}
                     for d in range(365)}

    def timed(self, limit, fn):
        start = time.perf_counter()
        result = fn()
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, limit,
                        f"{elapsed:.2f}s over {limit}s")
        return result

    def test_startup_parse_and_search(self):
        cards, _ = self.timed(
            3.0, lambda: flashdrill.parse_text(self.text))
        self.assertEqual(len(cards), 20000)
        flashdrill.search_cards(self.cards, "word1")  # warm
        hits = self.timed(
            1.0, lambda: flashdrill.search_cards(
                self.cards, "topic7"))
        self.assertEqual(len(hits), 400)

    def test_queues_and_today(self):
        self.timed(1.5, lambda: flashdrill.learn_queue(
            self.cards, self.stats, today=TODAY))
        self.timed(1.5, lambda: flashdrill.typed_queue(
            self.cards, self.stats, today=TODAY))
        info = self.timed(2.0, lambda:
                          flashdrill.today_recommendation(
                              self.cards, self.stats, self.daily,
                              None, today=TODAY))
        self.assertEqual(info["total"], 50)

    def test_stats_sweeps(self):
        self.timed(1.5, lambda: flashdrill.dashboard_stats(
            self.cards, self.stats, self.daily, TODAY))
        self.timed(2.0, lambda: flashdrill.stats_report(
            self.cards, self.stats, TODAY, self.daily))
        self.timed(1.5, lambda: flashdrill.deck_summaries(
            self.cards, self.stats, TODAY))
        self.timed(1.5, lambda: flashdrill.duplicate_questions(
            self.cards))
        self.timed(1.5, lambda: flashdrill.check_cards(
            self.cards, []))

    def test_export_and_exam(self):
        self.timed(3.0, lambda: flashdrill.export_cards(
            self.cards, "csv"))
        paper = self.timed(2.0, lambda: flashdrill.build_test_paper(
            self.cards, 20, rng=random.Random(1)))
        self.assertEqual(len(paper), 20)
        self.timed(2.0, lambda: flashdrill.test_kind_counts(
            self.cards))
        board = self.timed(1.0, lambda: flashdrill.match_board(
            self.cards, rng=random.Random(1)))
        self.assertEqual(board["pairs"], flashdrill.MATCH_PAIRS)

    def test_pools_and_edit(self):
        pool = self.timed(3.0, lambda: flashdrill.blocks_pool(
            self.cards))
        self.assertEqual(len(pool), 20000)
        out = self.timed(2.0, lambda:
                         flashdrill.delete_cards_from_text(
                             self.text, self.cards[::200]))
        remaining, _ = flashdrill.parse_text(out)
        self.assertEqual(len(remaining), 19900)

    def test_grading_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            flashdrill.save_stats(self.stats, path, self.daily)
            # Second save = the per-grade rewrite.
            self.timed(3.0, lambda: flashdrill.save_stats(
                self.stats, path, self.daily))
            loaded = flashdrill.load_stats(path)
            self.assertEqual(len(loaded), 20000)
            self.assertEqual(
                json.loads(path.read_text(encoding="utf-8"))
                ["version"], 3)


if __name__ == "__main__":
    unittest.main()
