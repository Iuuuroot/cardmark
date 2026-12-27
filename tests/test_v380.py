"""v3.8.0 core final scan.

All-mode boundary fuzz (empty / one card / duplicates / blank /
image-only / cloze / very long / junk text decks driven through
Learn, Match, Write, Spell, Dictation, Test, Blocks, Sprint,
Exam and multiple choice with their invariants: sessions always
terminate, a grade is emitted exactly once per finished card,
options are normalized-distinct and contain the correct answer,
scores/accuracy stay in range), junk-parameter healing (the
mode knobs that still crashed on corrupt settings values now
heal like their siblings), import/export round-trip property
tests (seeded random tricky cards; export -> import -> export
is a fixed point for CSV, Anki, deck text, share pack and share
code), and performance ceilings on a 10,000-card deck plus
pathological junk inputs.

True bug fixed here: an Anki field starting with '"' re-imported
through the csv reader as a quoted field — '"dq"' came back as
'dq' and an unclosed quote swallowed every following card into
one field.  Anki fields now carry &quot; (renders as " in Anki,
unescapes exactly on import).
"""
import random
import time
import unittest

import flashdrill
from flashdrill import Card

LONG = "字" * 50000
DECKS = {
    "empty": [],
    "one": [Card("Q1", "A1")],
    "dup": [Card("Q", "A"), Card("Q", "A"), Card("Q", "B"),
            Card("q", "a")],
    "blank": [Card("", ""), Card(" ", " "), Card("Q", ""),
              Card("", "A"), Card("!!!", "???")],
    "image": [Card("![x](assets/a.jpg)", "![y](assets/b.jpg)"),
              Card("![x](a.jpg) text", "ans")],
    "cloze": [Card("The [...] is [...].", "Paris; France",
                   cloze=True),
              Card("{{x}}", "x")],
    "long": [Card(LONG, "word " * 20000), Card("short", "ans"),
             Card("q2", "a" * 500)],
    "junktext": [Card("\x00\x01", "=cmd"),
                 Card("Q: n\nA: n", "A: x"),
                 Card("#only", "#ans"), Card("---", "***")],
    "sameans": [Card(f"Q{i}", "same") for i in range(10)],
    "sameq": [Card("same", f"A{i}") for i in range(10)],
    "normal": [Card(f"Question {i}?", f"Answer {i}", [f"t{i % 3}"],
                    hint=f"hint {i}") for i in range(20)],
    "unicode": [Card("café ☕", "naïve"), Card("日本語", "答え"),
                Card("Ａ", "Ｂ")],
}


class AllModeBoundaryTests(unittest.TestCase):
    def test_queues_unique_and_subset(self):
        for name, deck in DECKS.items():
            with self.subTest(deck=name):
                for queue in (
                        flashdrill.learn_queue(deck, {}),
                        flashdrill.typed_queue(deck, {}, mode="write"),
                        flashdrill.typed_queue(deck, {}, mode="spell"),
                        flashdrill.typed_queue(
                            deck, {}, mode="dictation"),
                        flashdrill.blocks_pool(deck),
                        flashdrill.sprint_pool(deck)):
                    ids = [c.id for c in queue]
                    self.assertEqual(len(set(ids)), len(ids))

    def test_learn_terminates_grade_once(self):
        for name, deck in DECKS.items():
            with self.subTest(deck=name):
                session = flashdrill.LearnSession(deck, pool=deck)
                grades = steps = 0
                while not session.done and steps < 2000:
                    question = session.question(
                        rng=random.Random(steps))
                    self.assertIsNotNone(question)
                    self.assertEqual(
                        question["options"]
                        [question["correct_index"]],
                        question["correct"])
                    # A couple of early misses, then correct:
                    # wrong answers re-queue but never wedge.
                    event = session.answer(steps >= 2)
                    if event and event["grade"] is not None:
                        grades += 1
                    steps += 1
                self.assertTrue(session.done)
                self.assertEqual(grades, session.total)
                self.assertIsNone(session.answer(True))
                report = session.report()
                self.assertTrue(0 <= report["accuracy"] <= 1)

    def test_match_board_and_game(self):
        for name, deck in DECKS.items():
            with self.subTest(deck=name):
                board = flashdrill.match_board(
                    deck, rng=random.Random(1))
                self.assertEqual(board["pairs"] * 2,
                                 len(board["tiles"]))
                tile_ids = [t["tile_id"] for t in board["tiles"]]
                self.assertEqual(len(set(tile_ids)), len(tile_ids))
                texts = [flashdrill.normalize_answer(t["text"])
                         for t in board["tiles"]]
                self.assertEqual(len(set(texts)), len(texts))
                game = flashdrill.MatchGame(
                    deck, rng=random.Random(1))
                by_card = {}
                for tile in game.tiles:
                    by_card.setdefault(
                        tile["card_id"], []).append(tile)
                for pair in by_card.values():
                    game.pick(pair[0]["tile_id"])
                    self.assertEqual(
                        game.pick(pair[1]["tile_id"])["result"],
                        "matched")
                self.assertTrue(game.done or game.pairs == 0)
                self.assertEqual(game.report()["matched"],
                                 game.pairs)

    def test_typed_modes_terminate_grade_once(self):
        for name, deck in DECKS.items():
            for mode in ("write", "spell", "dictation"):
                with self.subTest(deck=name, mode=mode):
                    session = flashdrill.TypedSession(
                        deck, mode=mode)
                    grades = steps = 0
                    while not session.done and steps < 3000:
                        self.assertTrue(session.expected)
                        act = steps % 5
                        if act == 0:
                            event = session.answer("")
                        elif act == 1:
                            event = session.answer(None)
                        elif act == 2:
                            event = session.answer(
                                "zzz wrong answer qqq")
                        elif act == 3:
                            event = session.answer(["junk"])
                        else:
                            event = session.answer(session.expected)
                        if event and event.get("grade") is not None:
                            grades += 1
                        steps += 1
                    self.assertTrue(session.done)
                    self.assertEqual(grades, session.total)
                    self.assertIsNone(session.answer("x"))
                    self.assertTrue(
                        0 <= session.report()["accuracy"] <= 1)

    def test_test_paper_invariants_and_session(self):
        for name, deck in DECKS.items():
            for kinds in (None, ["choice"], ["truefalse"],
                          ["matching"], ["written"]):
                with self.subTest(deck=name, kinds=kinds):
                    items = flashdrill.build_test_paper(
                        deck, count=10, kinds=kinds,
                        rng=random.Random(7))
                    ids = [it["card"].id for it in items]
                    self.assertEqual(len(set(ids)), len(ids))
                    for item in items:
                        if item["kind"] in ("choice", "matching"):
                            self.assertEqual(
                                item["options"]
                                [item["correct_index"]],
                                item["correct"])
                            keys = [flashdrill.normalize_answer(o)
                                    for o in item["options"]]
                            self.assertEqual(
                                len(set(keys)), len(keys))
                            self.assertGreaterEqual(
                                len(item["options"]), 2)
                        if item["kind"] == "truefalse":
                            if item["is_true"]:
                                self.assertEqual(
                                    item["statement"],
                                    item["correct"])
                            else:
                                self.assertNotEqual(
                                    flashdrill.normalize_answer(
                                        item["statement"]),
                                    flashdrill.normalize_answer(
                                        item["correct"]))
                    session = flashdrill.TestSession(items)
                    steps = 0
                    while not session.done and steps < 200:
                        item = session.current
                        if steps % 4 == 0:
                            session.answer(None)
                        elif steps % 4 == 1:
                            session.answer(["junk"])
                        elif item["kind"] == "written":
                            session.answer(item["correct"])
                        elif item["kind"] == "truefalse":
                            session.answer(item["is_true"])
                        else:
                            session.answer(item["correct_index"])
                        steps += 1
                    self.assertTrue(session.done)
                    report = session.report()
                    self.assertEqual(report["answered"],
                                     report["total"])
                    self.assertTrue(0 <= report["score"] <= 100)
                    self.assertIsNone(session.answer(0))

    def test_exam_blocks_sprint(self):
        for name, deck in DECKS.items():
            with self.subTest(deck=name):
                now = [1000.0]
                exam = flashdrill.ExamSession(
                    deck, minutes=10, clock=lambda: now[0])
                for card in deck:
                    exam.answer(card, True)
                    self.assertFalse(exam.answer(card, False))
                report = exam.report()
                self.assertLessEqual(report["answered"],
                                     report["total"])
                self.assertLessEqual(report["correct"],
                                     report["answered"])
                now[0] += 10 ** 9
                self.assertTrue(exam.done)

                blocks = flashdrill.BlocksGame(
                    deck, rng=random.Random(1))
                steps = 0
                while not blocks.done and steps < 500:
                    if steps % 3 == 0:
                        blocks.submit(None)
                    elif steps % 3 == 1:
                        blocks.submit(["junk"])
                    else:
                        blocks.submit(
                            blocks.current.answer
                            if blocks.current else "x")
                    if steps % 50 == 49:
                        blocks.tick(100)
                    steps += 1
                self.assertGreaterEqual(blocks.report()["lives"], 0)
                self.assertTrue(
                    0 <= blocks.report()["accuracy"] <= 1)

                clock = [0.0]
                sprint = flashdrill.SprintGame(
                    deck, seconds=60, rng=random.Random(1),
                    clock=lambda: clock[0])
                steps = 0
                while not sprint.done and steps < 200:
                    if steps % 3 == 0:
                        sprint.skip()
                    elif steps % 3 == 1:
                        sprint.submit("zzz wrong")
                    else:
                        sprint.submit(
                            sprint.current.answer
                            if sprint.current else "x")
                    steps += 1
                clock[0] += 10 ** 9
                self.assertTrue(sprint.done)
                self.assertEqual(sprint.submit("x")["result"],
                                 "done")
                self.assertTrue(
                    0 <= sprint.report()["accuracy"] <= 1)

    def test_multiple_choice_invariants(self):
        for name, deck in DECKS.items():
            for card in deck:
                for options in (0, 1, 2, 4, 999, -1, "junk", 2.5,
                                None):
                    with self.subTest(deck=name, options=options):
                        built = flashdrill.make_multiple_choice(
                            card, deck, options=options,
                            rng=random.Random(3))
                        if built is None:
                            continue
                        self.assertEqual(
                            built["options"]
                            [built["correct_index"]],
                            built["correct"])
                        keys = [flashdrill.normalize_answer(o)
                                for o in built["options"]]
                        self.assertEqual(len(set(keys)), len(keys))

    def test_summaries_survive_every_deck(self):
        for name, deck in DECKS.items():
            with self.subTest(deck=name):
                flashdrill.dashboard_stats(deck, {})
                flashdrill.mastery_summary(deck, {})
                flashdrill.deck_summaries(deck, {})
                flashdrill.today_recommendation(deck, {})
                flashdrill.test_kind_counts(deck)
                flashdrill.stats_report(deck, {})
                self.assertIsInstance(
                    flashdrill.printable_html(deck), str)
                self.assertIsInstance(
                    flashdrill.cards_to_deck_text(deck), str)


class JunkHealingTests(unittest.TestCase):
    """Corrupt-settings junk heals to defaults, never crashes."""

    def setUp(self):
        self.deck = [Card(f"Q{i}", f"A{i}") for i in range(5)]

    def test_numeric_knobs_heal(self):
        for junk in ("junk", None, float("nan"), float("inf"),
                     2.5, True, ["x"]):
            with self.subTest(junk=junk):
                board = flashdrill.match_board(
                    self.deck, pairs=junk, rng=random.Random(1))
                self.assertEqual(board["pairs"] * 2,
                                 len(board["tiles"]))
                flashdrill.MatchGame(self.deck, pairs=junk)
                session = flashdrill.LearnSession(
                    self.deck, target=junk)
                self.assertGreaterEqual(session.target, 1)
                self.assertLessEqual(session.target, 100)
                game = flashdrill.BlocksGame(self.deck, lives=junk)
                self.assertGreaterEqual(game.lives, 1)
                self.assertIsInstance(
                    flashdrill.learn_queue(
                        self.deck, {}, limit=junk), list)
                self.assertIsInstance(
                    flashdrill.typed_queue(
                        self.deck, {}, limit=junk), list)
                self.assertEqual(
                    flashdrill.quizlet_preview(
                        "a\tb", limit=junk)["total"], 1)

    def test_blocks_tick_junk_dt(self):
        game = flashdrill.BlocksGame(
            self.deck, rng=random.Random(1))
        for dt in (None, "junk", float("nan"), -5, ["x"]):
            event = game.tick(dt)
            self.assertEqual(event["result"], "falling")
            self.assertEqual(game.y, 0.0)
        # +inf is a real (if absurd) frame: the block lands.
        self.assertIn(game.tick(float("inf"))["result"],
                      ("landed", "game_over"))

    def test_none_deck_and_junk_stats(self):
        for stats in (None, "junk", 123, []):
            with self.subTest(stats=stats):
                flashdrill.dashboard_stats(self.deck, stats)
                flashdrill.mastery_summary(self.deck, stats)
                flashdrill.today_recommendation(self.deck, stats)
                flashdrill.learn_queue(self.deck, stats)
                flashdrill.typed_queue(self.deck, stats)
                flashdrill.sort_cards(
                    self.deck, stats, sort="accuracy")
                flashdrill.leech_cards(self.deck, stats)
                flashdrill.stats_report(self.deck, stats)
        self.assertEqual(flashdrill.LearnSession(None).total, 0)
        self.assertEqual(flashdrill.TypedSession(None).total, 0)
        self.assertEqual(
            flashdrill.match_board(None)["pairs"], 0)
        self.assertEqual(flashdrill.learn_queue(None, {}), [])
        self.assertEqual(flashdrill.typed_queue(None, {}), [])
        self.assertEqual(flashdrill.sort_cards(None, {}), [])
        self.assertEqual(flashdrill.leech_cards(None, None), [])
        self.assertIn("question", flashdrill.export_cards(
            None, "csv"))
        self.assertEqual(flashdrill.export_cards(None, "anki"), "")
        self.assertIn("Imported",
                      flashdrill.cards_to_deck_text(None))

    def test_junk_answers_and_picks(self):
        game = flashdrill.MatchGame(
            self.deck, rng=random.Random(1))
        for junk in (None, "", 123, ["x"], {"a": 1}, b"x"):
            self.assertEqual(game.pick(junk)["result"], "ignored")
        exam = flashdrill.ExamSession(self.deck)
        for junk in (None, "x", 123, ["x"],
                     Card("foreign", "x")):
            self.assertFalse(exam.answer(junk, True))
        self.assertEqual(exam.answered, 0)
        for junk in (["x"], {"a": 1}, None):
            self.assertEqual(
                flashdrill.check_typed_answer(junk, "paris")
                ["result"], "empty")
            self.assertEqual(
                flashdrill.check_typed_answer("paris", junk)
                ["result"], "wrong")
        self.assertEqual(
            flashdrill.normalize_typed_answer(42), "42")
        self.assertEqual(flashdrill.speech_text(["x"]), "")
        self.assertEqual(flashdrill.normalize_answer(None), "")
        self.assertEqual(flashdrill.markdown_to_html(123), "123")
        self.assertEqual(
            flashdrill.edit_distance(["x"], "abc"), 3)
        self.assertEqual(
            flashdrill.spell_hint("paris", reveals="junk")
            ["reveals"], 0)

    def test_junk_test_kinds_and_items(self):
        self.assertEqual(flashdrill.clean_test_kinds(123), [])
        self.assertEqual(
            flashdrill.build_test_paper(self.deck, kinds=123), [])
        session = flashdrill.TestSession(
            [None, "junk", {"kind": "written"}, 123])
        self.assertEqual(session.total, 0)
        self.assertTrue(session.done)
        self.assertEqual(session.report()["score"], 0)

    def test_junk_import_arguments(self):
        for fmt in (123, ["csv"], b"csv"):
            cards, _ = flashdrill.parse_import_text(
                "q1,a1\nq2,a2", fmt=fmt)
            self.assertIsInstance(cards, list)
        for existing in ("junk", 123, [None, "x"]):
            cards, _ = flashdrill.parse_import_text(
                "q1,a1", existing=existing)
            self.assertEqual(len(cards), 1)
            cards, _ = flashdrill.parse_quizlet_text(
                "q1\ta1", existing=existing)
            self.assertEqual(len(cards), 1)
        # Non-text import payloads heal to an empty import.
        self.assertEqual(flashdrill.parse_import_text(123)[0], [])
        self.assertEqual(flashdrill.parse_quizlet_text(None)[0], [])
        self.assertEqual(flashdrill.parse_text(123)[0], [])
        cards, _ = flashdrill.parse_text(
            "Q: a\nA: b".encode("utf-8"))
        self.assertEqual(len(cards), 1)


# Tricky but round-trippable card text (documented losses —
# CSV HTML/entity reading, deck cloze conversion, first-line
# space collapsing — are asserted separately below).
PIECES = ["apple", "a,b", "a\tb", 'say "hi"', '"dq"', '"unclosed',
          "line1\nline2", "#tag", "trailing #fruit", "=formula",
          "+plus", "-minus", "@at", "'quoted", "---", "***",
          "Q: nested", "A: nested", "Tags: x", "Hint: y",
          "emoji 🎉", "ＡＢＣ", "a;b", "a|b", "back\\slash",
          "café", "日本語", "**bold**", "![img](assets/x.jpg)",
          "[bracket]", "(paren)", "a:b", "question?"]


def random_cards(rng, count=12):
    return [Card(f"Q{i} " + rng.choice(PIECES),
                 rng.choice(PIECES),
                 tags=[rng.choice(
                     ["geo", "My Tag", '"quoted"', "a/b", "日本"])],
                 hint=rng.choice(["", rng.choice(PIECES)]))
            for i in range(count)]


def signature(cards):
    return [(c.question, c.answer, tuple(c.tags), c.hint)
            for c in cards]


class RoundTripPropertyTests(unittest.TestCase):
    def test_anki_quote_fields_do_not_swallow_cards(self):
        cards = [Card('"unclosed', "A1"), Card("Q2", "A2"),
                 Card('"dq"', '"ans"'),
                 Card("Q &quot; lit", 'a "b" c')]
        back, warnings = flashdrill.parse_import_text(
            flashdrill.export_cards(cards, "anki"), fmt="anki")
        self.assertEqual(warnings, [])
        self.assertEqual(
            [(c.question, c.answer) for c in back],
            [(c.question, c.answer) for c in cards])

    def test_export_import_fixed_point(self):
        rng = random.Random(20261227)
        for fmt in ("csv", "anki"):
            for _trial in range(60):
                cards = random_cards(rng)
                once, _ = flashdrill.parse_import_text(
                    flashdrill.export_cards(cards, fmt), fmt=fmt)
                # Anki has no hint column; CSV carries it.
                self.assertEqual(len(once), len(cards), fmt)
                twice, _ = flashdrill.parse_import_text(
                    flashdrill.export_cards(once, fmt), fmt=fmt)
                self.assertEqual(signature(once), signature(twice),
                                 fmt)

    def test_deck_text_fixed_point(self):
        rng = random.Random(20261227)
        for _trial in range(60):
            cards = random_cards(rng)
            once, _ = flashdrill.parse_text(
                flashdrill.cards_to_deck_text(cards))
            self.assertEqual(len(once), len(cards))
            twice, _ = flashdrill.parse_text(
                flashdrill.cards_to_deck_text(once))
            self.assertEqual(signature(once), signature(twice))

    def test_share_pack_and_code_exact(self):
        rng = random.Random(20261227)
        for _trial in range(30):
            cards = random_cards(rng)
            pack = flashdrill.make_share_pack(cards, name="x")
            back = flashdrill.parse_share_pack(
                flashdrill.share_pack_json(pack))["cards"]
            self.assertEqual(
                [(c.question, c.answer, c.hint) for c in back],
                [(c.question, c.answer, c.hint) for c in cards])
            coded = flashdrill.decode_share_code(
                flashdrill.encode_share_code(pack))["cards"]
            self.assertEqual(
                [(c.question, c.answer) for c in coded],
                [(c.question, c.answer) for c in cards])

    def test_quizlet_round_trip_simple_cards(self):
        cards = [Card(f"term {i}", f"definition {i}")
                 for i in range(20)]
        text = "\n".join(f"{c.question}\t{c.answer}"
                         for c in cards)
        back, warnings = flashdrill.parse_quizlet_text(text)
        self.assertEqual(warnings, [])
        self.assertEqual(
            [(c.question, c.answer) for c in back],
            [(c.question, c.answer) for c in cards])

    def test_backup_merge_idempotent(self):
        stats = {f"id{i}": {"right": i, "wrong": 1, "ease": 2.5,
                            "interval": i, "due": "2027-01-01",
                            "reps": i}
                 for i in range(10)}
        daily = {"2026-12-27": {"reviewed": 5, "correct": 4,
                                "wrong": 1}}
        parsed = flashdrill.parse_backup(
            flashdrill.make_backup(stats, daily))
        merged_stats, merged_daily, _ = flashdrill.merge_backup(
            stats, daily, parsed)
        again_stats, again_daily, _ = flashdrill.merge_backup(
            merged_stats, merged_daily, parsed)
        self.assertEqual(merged_stats, again_stats)
        self.assertEqual(merged_daily, again_daily)

    def test_documented_losses_stay_documented(self):
        # CSV import reads HTML/entities (Anki export does not
        # lose them); deck text converts {{cloze}} to [...].
        cards = [Card("Q <b>x</b>", "&amp;")]
        back, _ = flashdrill.parse_import_text(
            flashdrill.export_cards(cards, "anki"), fmt="anki")
        self.assertEqual(back[0].question, "Q <b>x</b>")
        self.assertEqual(back[0].answer, "&amp;")
        cloze, _ = flashdrill.parse_text(
            flashdrill.cards_to_deck_text(
                [Card("Capital {{Paris}}", "Paris")]))
        self.assertEqual(cloze[0].question, "Capital [...]")
        self.assertTrue(cloze[0].cloze)


class PerformanceTests(unittest.TestCase):
    """Generous ceilings (~4x local) so slow CI stays green while
    a quadratic regression still trips them."""

    @classmethod
    def setUpClass(cls):
        cls.big = [Card(f"Question {i} biology mitochondria",
                        f"Answer {i} photosynthesis",
                        [f"t{i % 20}"], hint=f"hint {i}")
                   for i in range(10000)]

    def assert_fast(self, label, ceiling, fn):
        start = time.perf_counter()
        result = fn()
        elapsed = time.perf_counter() - start
        self.assertLess(
            elapsed, ceiling,
            f"{label} took {elapsed:.2f}s (ceiling {ceiling}s)")
        return result

    def test_large_deck_operations(self):
        big = self.big
        deck_text = flashdrill.cards_to_deck_text(big)
        parsed = self.assert_fast(
            "parse deck 10k", 2.0,
            lambda: flashdrill.parse_text(deck_text)[0])
        self.assertEqual(len(parsed), 10000)
        csv_text = self.assert_fast(
            "export csv 10k", 1.0,
            lambda: flashdrill.export_cards(big, "csv"))
        imported = self.assert_fast(
            "import csv 10k", 2.0,
            lambda: flashdrill.parse_import_text(
                csv_text, fmt="csv")[0])
        self.assertEqual(len(imported), 10000)
        anki_text = flashdrill.export_cards(big, "anki")
        self.assert_fast(
            "import anki 10k", 2.0,
            lambda: flashdrill.parse_import_text(
                anki_text, fmt="anki"))
        cold = [Card(c.question, c.answer, list(c.tags),
                     hint=c.hint) for c in big]
        self.assert_fast(
            "test_kind_counts 10k cold", 2.5,
            lambda: flashdrill.test_kind_counts(cold))
        self.assert_fast(
            "build_test_paper 10k", 2.0,
            lambda: flashdrill.build_test_paper(
                big, count=20, rng=random.Random(1)))
        self.assert_fast("learn_queue 10k", 1.0,
                         lambda: flashdrill.learn_queue(big, {}))
        self.assert_fast(
            "typed_queue 10k", 1.0,
            lambda: flashdrill.typed_queue(
                big, {}, mode="spell"))
        self.assert_fast(
            "match_board 10k", 1.0,
            lambda: flashdrill.match_board(
                big, rng=random.Random(1)))
        self.assert_fast("dashboard 10k", 1.0,
                         lambda: flashdrill.dashboard_stats(
                             big, {}))
        self.assert_fast("today 10k", 1.0,
                         lambda: flashdrill.today_recommendation(
                             big, {}))
        flashdrill.search_cards(big, "mitochondria")  # warm
        self.assert_fast(
            "search 10k x5 warm", 1.0,
            lambda: [flashdrill.search_cards(big, q) for q in
                     ("mitochondria", "zzzznotfound",
                      "biology photosynthesis", "#t1",
                      "question zzzznotfound")])
        self.assert_fast(
            "share pack 10k", 2.0,
            lambda: flashdrill.share_pack_json(
                flashdrill.make_share_pack(big)))
        self.assert_fast("printable 10k", 2.0,
                         lambda: flashdrill.printable_html(big))
        quizlet = "\n".join(f"term{i}\tdef{i}"
                            for i in range(10000))
        self.assert_fast(
            "quizlet import 10k", 1.0,
            lambda: flashdrill.parse_quizlet_text(quizlet))

    def test_pathological_junk_inputs(self):
        self.assert_fast(
            "check_typed 100k paste", 1.0,
            lambda: flashdrill.check_typed_answer(
                "a" * 100000, "paris"))
        self.assert_fast(
            "parse cloze junk", 1.0,
            lambda: flashdrill.parse_text(
                "Q: " + "{{" * 50000 + "\nA: x"))
        self.assert_fast(
            "import html junk", 1.0,
            lambda: flashdrill.parse_import_text(
                "<" * 100000 + ",ans"))
        self.assert_fast(
            "markdown junk", 1.0,
            lambda: flashdrill.markdown_to_html(
                "**" * 20000 + "x"))
        self.assert_fast(
            "bounded edit distance", 1.0,
            lambda: flashdrill.edit_distance(
                "a" * 5000, "b" * 5000, limit=3))


if __name__ == "__main__":
    unittest.main()
