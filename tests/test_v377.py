"""v3.7.7 core correctness fixes.

Covers: content lines after a ``Tags:`` line continuing the
question (or the heading/list answer) instead of vanishing;
purely numeric hashtags (#123) staying question text while
Chinese inline tags (#生物) harvest like ASCII ones, in decks
and imports; photo paths with spaces/parentheses round-tripping
through format_photo_card/parse, percent-escapes decoding in
resolve_image_path, and every scheme (file: included) blocked;
share-pack make/parse agreeing on single-sided cards with
truncation reported instead of silent; import card cap with a
truncation warning; study-plan projected_finish simulated day
by day respecting due dates; one mastery definition everywhere;
tag filtering case-insensitive on both sides.  Formats are
unchanged apart from additive report fields.
"""
import random
import unittest
from datetime import date, timedelta
from pathlib import Path

import flashdrill
from flashdrill import Card

TODAY = date(2026, 12, 27)


def parse(text):
    cards, issues = flashdrill.parse_text(text)
    return cards, issues


class TagsLineContinuationTests(unittest.TestCase):
    def test_question_continues_after_tags(self):
        cards, issues = parse(
            "Q: first line\nTags: math\nsecond line\nA: ans\n")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].question, "first line\nsecond line")
        self.assertEqual(cards[0].answer, "ans")
        self.assertEqual(cards[0].tags, ["math"])

    def test_bullet_and_fence_and_escaped_after_tags(self):
        cards, _ = parse(
            "Q: first\nTags: math\n- bullet continuation\nA: ans\n")
        self.assertEqual(cards[0].question,
                         "first\n- bullet continuation")
        cards, _ = parse(
            "Q: first\nTags: math\n```\ncode\n```\nA: ans\n")
        self.assertEqual(cards[0].question, "first\n```\ncode\n```")
        self.assertEqual(cards[0].answer, "ans")
        cards, _ = parse(
            "Q: first\nTags: math\n\\Q: not a card\nA: ans\n")
        self.assertEqual(cards[0].question, "first\nQ: not a card")

    def test_heading_and_list_answer_after_tags(self):
        cards, issues = parse("## heading q\nTags: math\nthe answer\n")
        self.assertEqual(issues, [])
        self.assertEqual((cards[0].question, cards[0].answer),
                         ("heading q", "the answer"))
        cards, issues = parse(
            "- list q\nTags: math\n  - list answer\n")
        self.assertEqual(issues, [])
        self.assertEqual((cards[0].question, cards[0].answer),
                         ("list q", "list answer"))

    def test_tags_then_answer_marker_and_second_tags(self):
        cards, _ = parse("Q: q\nTags: a\nmore q\nTags: b\nA: ans\n")
        self.assertEqual(cards[0].question, "q\nmore q")
        self.assertEqual(cards[0].tags, ["a", "b"])
        # Tags after the answer still allow answer continuation.
        cards, _ = parse("Q: q\nA: first\nTags: a\nsecond\n")
        self.assertEqual(cards[0].answer, "first\nsecond")

    def test_delete_span_includes_tags_continuation(self):
        text = ("Q: first\nTags: math\nsecond\nA: ans\n\n"
                "Q: next\nA: n\n")
        cards, _ = parse(text)
        self.assertEqual(
            flashdrill.delete_card_from_text(text, cards[0]),
            "Q: next\nA: n\n")
        text = ("- list q\nTags: math\n  - list answer\n\n"
                "- next q\n  - next a\n")
        cards, _ = parse(text)
        self.assertEqual(
            flashdrill.delete_card_from_text(text, cards[0]),
            "- next q\n  - next a\n")


class InlineTagTests(unittest.TestCase):
    def test_numeric_hashtag_is_not_a_tag(self):
        cards, _ = parse("Q: issue #123 fixed? #456\nA: yes\n")
        self.assertEqual(cards[0].question, "issue #123 fixed? #456")
        self.assertEqual(cards[0].tags, [])
        cards, _ = parse("Q: room #123-4 and #123/4\nA: x\n")
        self.assertEqual(cards[0].tags, [])
        self.assertIn("#123-4", cards[0].question)

    def test_chinese_and_mixed_inline_tags(self):
        cards, _ = parse(
            "Q: 什麼是光合作用 #生物 #考試重點\nA: x\n")
        self.assertEqual(cards[0].question, "什麼是光合作用")
        self.assertEqual(cards[0].tags, ["生物", "考試重點"])
        cards, _ = parse("Q: q #生物abc #abc生物 #2026考試 #123abc\n"
                         "A: x\n")
        self.assertEqual(cards[0].question, "q")
        self.assertEqual(cards[0].tags,
                         ["123abc", "2026考試", "abc生物", "生物abc"])

    def test_written_chinese_hashtag_stays_question_text(self):
        block = flashdrill.format_text_card(
            "什麼是光合作用 #生物", "x")
        cards, issues = parse(block)
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].question, "什麼是光合作用 #生物")
        self.assertEqual(cards[0].tags, [])

    def test_import_inline_tags_same_rule(self):
        cards, warnings = flashdrill.parse_import_text(
            "什麼是光合作用 #生物,ans\nissue #123,ans2\n", fmt="csv")
        self.assertEqual(warnings, [])
        self.assertEqual([(c.question, c.tags) for c in cards],
                         [("什麼是光合作用", ["生物"]),
                          ("issue #123", [])])
        cards, _ = flashdrill.parse_quizlet_text("題目 #考試\t答案\n")
        self.assertEqual(cards[0].tags, ["考試"])


class PhotoPathTests(unittest.TestCase):
    def test_space_and_paren_paths_round_trip(self):
        for reference in ("assets/my photo (1).jpg",
                          "assets/a b.jpg", "assets/a)b.jpg",
                          "assets/photo(1).jpg",
                          "assets/貓 (2).png", "assets/cat.jpg"):
            block = flashdrill.format_photo_card(
                reference, "q", "a")
            cards, issues = parse(block)
            self.assertEqual(issues, [], reference)
            self.assertEqual(
                flashdrill.extract_images(cards[0].question),
                [("photo", reference)], reference)
            self.assertEqual(
                flashdrill.resolve_image_path(
                    "decks/deck.md", reference),
                Path("decks").resolve() / reference, reference)
        # Ordinary references stay in the plain form.
        self.assertIn("![photo](assets/cat.jpg)",
                      flashdrill.format_photo_card(
                          "assets/cat.jpg", "q", "a"))
        # Answer placement round-trips too.
        block = flashdrill.format_photo_card(
            "assets/my photo.jpg", "q", "a", placement="answer")
        cards, _ = parse(block)
        self.assertEqual(flashdrill.extract_images(cards[0].answer),
                         [("photo", "assets/my photo.jpg")])

    def test_bare_balanced_paren_path_parses(self):
        self.assertEqual(
            flashdrill.extract_images(
                "![a](assets/photo(1).jpg) tail"),
            [("a", "assets/photo(1).jpg")])

    def test_resolve_unquotes(self):
        self.assertEqual(
            flashdrill.resolve_image_path(
                "decks/deck.md",
                "assets/my%20photo%20%281%29.jpg"),
            Path("decks/assets/my photo (1).jpg").resolve())
        self.assertEqual(
            flashdrill.resolve_image_path(
                "deck.md", "<assets/my photo.jpg>"),
            Path("assets/my photo.jpg").resolve())
        # A literal percent sign is not an escape.
        self.assertEqual(
            flashdrill.resolve_image_path(
                "deck.md", "assets/100%.jpg"),
            Path("assets/100%.jpg").resolve())

    def test_resolve_blocks_every_scheme(self):
        for reference in ("file:///etc/passwd", "file:assets/x.jpg",
                          "FILE:///x", "https://example.com/x.jpg",
                          "http://example.com/x.jpg",
                          "data:image/png;base64,AAAA",
                          "mailto:a@example.com",
                          "javascript:alert(1)", "//example.com/x.jpg",
                          "ftp://example.com/x.jpg"):
            self.assertIsNone(
                flashdrill.resolve_image_path("deck.md", reference),
                reference)
        # A Windows drive path is local, not a scheme (but must
        # still live under the deck folder).
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            deck = str(Path(tmp) / "deck.md")
            inside = str(Path(tmp) / "photos" / "cat.jpg")
            self.assertIsNotNone(flashdrill.resolve_image_path(
                deck, inside))


class SharePackConsistencyTests(unittest.TestCase):
    def test_single_sided_cards_drop_on_both_ends(self):
        pack = flashdrill.make_share_pack([
            Card("q only", ""), Card("", "a only"),
            Card("q2", "a2"), Card("", "")])
        self.assertEqual(pack["card_count"], 1)
        self.assertEqual(pack["dropped_cards"], 3)
        self.assertFalse(pack["truncated"])
        parsed = flashdrill.parse_share_pack(pack)
        self.assertEqual(parsed["card_count"], pack["card_count"])
        self.assertEqual(parsed["dropped_cards"], 3)
        self.assertFalse(parsed["truncated"])
        # A hand-made pack with single-sided entries reports too.
        raw = {"kind": flashdrill.SHARE_KIND, "share_version": 1,
               "cards": [{"question": "q", "answer": "a"},
                         {"question": "only"},
                         {"answer": "only"}, "junk"]}
        parsed = flashdrill.parse_share_pack(raw)
        self.assertEqual(parsed["card_count"], 1)
        self.assertEqual(parsed["dropped_cards"], 3)

    def test_card_cap_truncation_reported(self):
        pack = flashdrill.make_share_pack(
            [Card(f"q{i}", f"a{i}")
             for i in range(flashdrill.SHARE_MAX_CARDS + 3)])
        self.assertEqual(pack["card_count"],
                         flashdrill.SHARE_MAX_CARDS)
        self.assertTrue(pack["truncated"])
        self.assertEqual(pack["dropped_cards"], 3)
        parsed = flashdrill.parse_share_pack(pack)
        self.assertTrue(parsed["truncated"])
        self.assertEqual(parsed["dropped_cards"], 3)
        preview = flashdrill.share_pack_preview(pack)
        self.assertTrue(preview["truncated"])
        self.assertEqual(preview["dropped_cards"], 3)
        self.assertIn("截斷", flashdrill.share_text(pack))
        # Parse-side overflow (hand-made oversized pack).
        raw = {"kind": flashdrill.SHARE_KIND, "share_version": 1,
               "cards": [{"question": f"q{i}", "answer": "a"}
                         for i in range(
                             flashdrill.SHARE_MAX_CARDS + 2)]}
        parsed = flashdrill.parse_share_pack(raw)
        self.assertEqual(parsed["card_count"],
                         flashdrill.SHARE_MAX_CARDS)
        self.assertTrue(parsed["truncated"])
        self.assertEqual(parsed["dropped_cards"], 2)

    def test_field_truncation_reported(self):
        pack = flashdrill.make_share_pack(
            [Card("q" * (flashdrill.SHARE_MAX_FIELD + 1), "a")])
        self.assertTrue(pack["truncated"])
        self.assertEqual(pack["truncated_cards"], 1)
        parsed = flashdrill.parse_share_pack(pack)
        self.assertTrue(parsed["truncated"])
        self.assertEqual(parsed["truncated_cards"], 1)
        self.assertEqual(len(parsed["cards"][0].question),
                         flashdrill.SHARE_MAX_FIELD)


class ImportCapTests(unittest.TestCase):
    def test_csv_import_cap_and_warning(self):
        text = "\n".join(
            f"q{i},a{i}"
            for i in range(flashdrill.IMPORT_MAX_CARDS + 5))
        cards, warnings = flashdrill.parse_import_text(
            text, fmt="csv")
        self.assertEqual(len(cards), flashdrill.IMPORT_MAX_CARDS)
        self.assertEqual(len(warnings), 1)
        self.assertIn("truncated", warnings[0])
        self.assertIn("5 more row(s)", warnings[0])

    def test_quizlet_import_cap_and_warning(self):
        text = "\n".join(
            f"q{i}\ta{i}"
            for i in range(flashdrill.IMPORT_MAX_CARDS + 2))
        cards, warnings = flashdrill.parse_quizlet_text(text)
        self.assertEqual(len(cards), flashdrill.IMPORT_MAX_CARDS)
        self.assertEqual(len(warnings), 1)
        self.assertIn("truncated", warnings[0])

    def test_exactly_at_cap_no_warning_and_warnings_capped(self):
        text = "\n".join(
            f"q{i},a{i}"
            for i in range(flashdrill.IMPORT_MAX_CARDS))
        cards, warnings = flashdrill.parse_import_text(
            text, fmt="csv")
        self.assertEqual(len(cards), flashdrill.IMPORT_MAX_CARDS)
        self.assertEqual(warnings, [])
        dup = "\n".join("same,ans" for _ in range(300))
        cards, warnings = flashdrill.parse_import_text(
            dup, fmt="csv")
        self.assertEqual(len(cards), 1)
        self.assertLessEqual(len(warnings), 101)
        self.assertIn("suppressed", warnings[-1])


def seen(deck, due_offsets, right=1, wrong=0, reps=1):
    return {card.id: {
        "right": right, "wrong": wrong, "reps": reps,
        "due": (TODAY + timedelta(days=offset)).isoformat(),
        "last_reviewed": TODAY.isoformat()}
        for card, offset in zip(deck, due_offsets)}


class StudyPlanProjectionTests(unittest.TestCase):
    def forecast(self, deck, stats, plan):
        return flashdrill.study_plan_forecast(
            deck, stats, {}, plan, today=TODAY)

    def test_reviews_cannot_finish_before_due(self):
        deck = [Card(f"q{i}", f"a{i}") for i in range(10)]
        info = self.forecast(deck, seen(deck, [30] * 10), {
            "target_date": (TODAY + timedelta(days=60)).isoformat(),
            "daily_new": 10, "daily_review": 1})
        # Due on day 30, then 10 reviews at 1/day: day 39.
        self.assertEqual(info["projected_finish"],
                         (TODAY + timedelta(days=39)).isoformat())

    def test_staggered_due_dates(self):
        deck = [Card(f"q{i}", f"a{i}") for i in range(10)]
        info = self.forecast(deck, seen(deck, range(10)), {
            "target_date": (TODAY + timedelta(days=60)).isoformat(),
            "daily_new": 10, "daily_review": 10})
        self.assertEqual(info["projected_finish"],
                         (TODAY + timedelta(days=9)).isoformat())

    def test_backlog_carries_over(self):
        deck = [Card(f"q{i}", f"a{i}") for i in range(20)]
        stats = seen(deck, [0] * 10 + [2] * 10)
        info = self.forecast(deck, stats, {
            "target_date": (TODAY + timedelta(days=60)).isoformat(),
            "daily_new": 10, "daily_review": 3})
        # Days 0-1 clear 6, day 2 backlog 4+10, clears day 6.
        self.assertEqual(info["projected_finish"],
                         (TODAY + timedelta(days=6)).isoformat())

    def test_new_intake_and_idle_gap(self):
        deck = [Card(f"n{i}", f"a{i}") for i in range(29)]
        info = self.forecast(deck, {}, {
            "target_date": "2027-01-06", "daily_new": 5,
            "daily_review": 20})
        self.assertEqual(info["projected_finish"], "2027-01-01")
        # Behind when reviews due just before the target cannot
        # be cleared by it at the daily review pace.
        deck = [Card(f"q{i}", f"a{i}") for i in range(3)]
        info = self.forecast(deck, seen(deck, [9, 9, 9]), {
            "target_date": (TODAY + timedelta(days=10)).isoformat(),
            "daily_new": 5, "daily_review": 1})
        self.assertEqual(info["status"], "behind")
        self.assertLess(info["slack_days"], 0)

    def test_review_finish_offset_matches_brute_force(self):
        def brute(buckets, per_day):
            arrivals = {}
            for offset, count in buckets:
                arrivals[offset] = arrivals.get(offset, 0) + count
            backlog = 0
            last = -1
            day = 0
            while True:
                backlog += arrivals.get(day, 0)
                if backlog:
                    backlog = max(0, backlog - per_day)
                    last = day
                if day > max(arrivals, default=-1) and not backlog:
                    return last
                day += 1

        rng = random.Random(7)
        for _ in range(300):
            merged = {}
            for _ in range(rng.randrange(0, 6)):
                offset = rng.randrange(0, 20)
                merged[offset] = merged.get(offset, 0) \
                    + rng.randrange(1, 15)
            buckets = sorted(merged.items())
            per_day = rng.randrange(1, 8)
            self.assertEqual(
                flashdrill._review_finish_offset(buckets, per_day),
                brute(buckets, per_day), (buckets, per_day))


class MasteryAndFilterTests(unittest.TestCase):
    def test_one_mastery_definition_everywhere(self):
        mastered = {"right": 10, "wrong": 0, "reps": 5,
                    "interval": 6,
                    "last_reviewed": TODAY.isoformat()}
        long_interval = {"right": 1, "wrong": 9, "reps": 1,
                         "interval": 30,
                         "last_reviewed": TODAY.isoformat()}
        deck = [Card("q1", "a1"), Card("q2", "a2")]
        stats = {deck[0].id: mastered, deck[1].id: long_interval}
        self.assertEqual(flashdrill.mastery_bucket(mastered),
                         "mastered")
        self.assertEqual(flashdrill.mastery_bucket(long_interval),
                         "learning")
        summary = flashdrill.mastery_summary(deck, stats)
        self.assertEqual(summary["mastered"], 1)
        report = flashdrill.stats_report(deck, stats, today=TODAY)
        self.assertIn("Mastered:       1 ", report)
        info = flashdrill.study_plan_forecast(
            deck, stats, {}, {"daily_new": 5, "daily_review": 5},
            today=TODAY)
        self.assertEqual(info["mastered"], 1)
        self.assertEqual(info["learning"], 1)

    def test_filter_tag_case_both_sides(self):
        deck = [Card("q1", "a1", ["Math"]),
                Card("q2", "a2", ["math"]),
                Card("q3", "a3", ["生物"]),
                Card("q4", "a4", ["other"])]
        for wanted in (["math"], ["MATH"], ["#Math "], "Math"):
            result = flashdrill.filter_cards(deck, {}, tags=wanted)
            self.assertEqual([c.question for c in result],
                             ["q1", "q2"], wanted)
        result = flashdrill.filter_cards(deck, {}, tags=["生物"])
        self.assertEqual([c.question for c in result], ["q3"])
        self.assertEqual(
            flashdrill.filter_cards(deck, {}, tags=["nope"]), [])


if __name__ == "__main__":
    unittest.main()
