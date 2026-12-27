"""v3.8.2 core polish.

Long-content rendering/printing, Markdown boundaries, and a
performance-threshold rescan.

True bugs fixed here: the render grammar disagreed with the
image grammar (``format_photo_card`` writes angle-bracket
destinations for filenames with spaces/parentheses, and those
rendered as literal text or a src still wearing its ``<>``);
``snake_case`` emphasised its middle; ``2 * 3 * 4`` was
italic; list HTML could emit ``</li></li>`` and mistook
marker-lookalike content for a new item; CRLF pastes kept a
stray ``\\r`` on every line; a one-line ```` ```a``` ```` was
swallowed whole as a fence; ``Card(tags=None)`` survived
construction and crashed printable/stats/MC; a bare-string
``tags="solo"`` wrote/exported/printed as ``s``, ``o``, ``l``;
and the printable table had no defence against one unbroken
token blowing the printed page wide (plus a double list
bullet: the browser's and the segment prefix's).
"""
import random
import time
import unittest

import flashdrill
from flashdrill import Card


def assert_fast(case, label, ceiling, fn):
    start = time.perf_counter()
    result = fn()
    elapsed = time.perf_counter() - start
    case.assertLess(
        elapsed, ceiling,
        f"{label} took {elapsed:.2f}s (ceiling {ceiling}s)")
    return result


class AngleDestinationTests(unittest.TestCase):
    def test_photo_card_angle_destination_renders(self):
        # The exact form format_photo_card writes for a filename
        # with spaces/parentheses must render as an image, with
        # the same src extract_images reports.
        for reference in ("assets/my photo (1).jpg",
                          "assets/pic(1).jpg",
                          "assets/normal.jpg"):
            text = flashdrill.format_photo_card(
                reference, "Q?", "A")
            cards, issues = flashdrill.parse_text(text)
            self.assertEqual(issues, [])
            question = cards[0].question
            self.assertEqual(
                flashdrill.extract_images(question),
                [("photo", reference)])
            images = [s for s in
                      flashdrill.markdown_segments(question)
                      if s["kind"] == "image"]
            self.assertEqual(
                [(s["alt"], s["src"]) for s in images],
                [("photo", reference)])
            html = flashdrill.markdown_to_html(question)
            self.assertIn("<img ", html)
            self.assertNotIn("&lt;assets", html)

    def test_link_destination_shapes(self):
        cases = [
            ("[a](<https://x.com/a b>)",
             'href="https://x.com/a%20b"'),
            ("[a](<https://x.com>)", 'href="https://x.com"'),
            ('[a](https://x.com "title")',
             'href="https://x.com"'),
            ("[a](https://x.com 'title')",
             'href="https://x.com"'),
            ("[a]( https://x.com )", 'href="https://x.com"'),
            ("[a](https://x.com/a_(b))",
             'href="https://x.com/a_(b)"'),
            ('![a](pic.png "t")', 'src="pic.png"'),
            ("![a](<my photo.jpg>)", 'src="my%20photo.jpg"'),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                self.assertIn(
                    needle, flashdrill.markdown_to_html(source))

    def test_invalid_destinations_stay_literal(self):
        for source in ("[a]()", "[a](<>)", "[a](url extra)",
                       '[a](url "unclosed)', "[a](https://x"):
            with self.subTest(source=source):
                html = flashdrill.markdown_to_html(source)
                self.assertNotIn("<a ", html)
                self.assertIn("a", html)
        # Unsafe schemes still never become links, angle or not.
        html = flashdrill.markdown_to_html(
            "[a](<javascript:alert(1)>)")
        self.assertNotIn("javascript:", html)
        self.assertNotIn("<a ", html)


class EmphasisBoundaryTests(unittest.TestCase):
    def test_intraword_underscore_is_literal(self):
        for source in ("snake_case_name", "a_b_c",
                       "file_name_v2.py", "my__init__",
                       "_b_c", "__a__b"):
            with self.subTest(source=source):
                self.assertEqual(
                    flashdrill.markdown_to_html(source), source)

    def test_underscore_emphasis_still_works(self):
        cases = [
            ("a _b_ c", "a <em>b</em> c"),
            ("(_b_)", "(<em>b</em>)"),
            ("__init__ method", "<strong>init</strong> method"),
            ("x.__init__()", "x.<strong>init</strong>()"),
            ("_a_b c_", "<em>a_b c</em>"),
            ("_use snake_case and other_name here_",
             "<em>use snake_case and other_name here</em>"),
            # No spaces around CJK emphasis is the usual way
            # to write it; only ASCII word chars block.
            ("中文_重點_中文", "中文<em>重點</em>中文"),
            ("中文__重點__中文", "中文<strong>重點</strong>中文"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(
                    flashdrill.markdown_to_html(source), expected)

    def test_spaced_asterisk_is_multiplication(self):
        self.assertEqual(
            flashdrill.markdown_to_html("2 * 3 * 4"),
            "2 * 3 * 4")
        self.assertEqual(
            flashdrill.markdown_to_html("a *b* c"),
            "a <em>b</em> c")
        # Bold stays lenient about inner whitespace.
        self.assertEqual(
            flashdrill.markdown_to_html("** b **"),
            "<strong> b </strong>")

    def test_grammar_unchanged_sample(self):
        segments = flashdrill._md_inline(
            "**bold *it* end** and `code` [link](https://x.y) "
            "![alt](img.png) _under_ __strong__", [])
        by_text = {s["text"]: s for s in segments if s["text"]}
        self.assertIn("bold", by_text["bold "]["styles"])
        self.assertEqual(by_text["it"]["styles"],
                         ["bold", "italic"])
        self.assertEqual(by_text["link"]["href"], "https://x.y")
        self.assertIn("italic", by_text["under"]["styles"])
        self.assertIn("bold", by_text["strong"]["styles"])


class ListHtmlTests(unittest.TestCase):
    def test_valid_nesting_every_shape(self):
        cases = [
            ("- a\n- b\n\nplain",
             "<ul><li>• a</li><li>• b</li></ul>plain"),
            ("1. a\n2. b",
             "<ul><li>1. a</li><li>2. b</li></ul>"),
            ("- a\n\n- b",
             "<ul><li>• a</li><li>• b</li></ul>"),
            ("- a\nplain",
             "<ul><li>• a</li></ul>plain"),
            ("plain\n- a",
             "plain<br><ul><li>• a</li></ul>"),
            ("- a\n```\ncode\n```",
             "<ul><li>• a</li></ul><code>code<br></code>"),
            ("- ![x](y.png)\n- b",
             '<ul><li>• <img alt="x" src="y.png"></li>'
             "<li>• b</li></ul>"),
            ("a\n\nb", "a<br><br>b"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                html = flashdrill.markdown_to_html(source)
                self.assertEqual(html, expected)
                self.assertNotIn("</li></li>", html)
                self.assertEqual(
                    html.count("<li>"), html.count("</li>"))
                self.assertEqual(
                    html.count("<ul>"), html.count("</ul>"))

    def test_marker_lookalike_content_is_not_an_item(self):
        self.assertEqual(
            flashdrill.markdown_to_html("- 1. first\n- 2. second"),
            "<ul><li>• 1. first</li>"
            "<li>• 2. second</li></ul>")
        segments = flashdrill.markdown_segments("- 1. first")
        markers = [s for s in segments if s.get("marker")]
        self.assertEqual(len(markers), 1)
        self.assertEqual(markers[0]["text"], "• ")


class LineEndingAndFenceTests(unittest.TestCase):
    def test_crlf_and_cr_normalise(self):
        html = flashdrill.markdown_to_html(
            "- a\r\n- b\r\nplain\r\n")
        self.assertNotIn("\r", html)
        self.assertEqual(
            html, "<ul><li>• a</li><li>• b</li></ul>plain<br>")
        self.assertEqual(
            flashdrill.markdown_to_html("line1\rline2"),
            "line1<br>line2")
        segments = flashdrill.markdown_segments("a\r\nb")
        self.assertNotIn(
            "\r", "".join(s["text"] for s in segments))

    def test_one_line_fence_keeps_its_content(self):
        html = flashdrill.markdown_to_html("```a```")
        self.assertIn("a", html)
        self.assertIn("<code>a</code>", html)
        # A real fence still fences.
        self.assertEqual(
            flashdrill.markdown_to_html("```\ncode\n```"),
            "<code>code<br></code>")
        self.assertEqual(
            flashdrill.markdown_to_html(
                "```python\nx = 1\n```"),
            "<code>x = 1<br></code>")


class PrintableLongContentTests(unittest.TestCase):
    def test_long_token_css_defences(self):
        long_token = "https://example.com/" + "a" * 500
        card = Card(long_token, "答" * 500, tags=["t"],
                    hint="- one\n- two")
        html = flashdrill.printable_html([card])
        self.assertIn(long_token, html)
        for needle in ("table-layout:fixed",
                       "overflow-wrap:anywhere",
                       "list-style:none",
                       "table-header-group",
                       "@page{margin:12mm}",
                       "<colgroup>"):
            self.assertIn(needle, html)

    def test_tags_none_heals_at_construction(self):
        card = Card("Q", "A", tags=None)
        self.assertEqual(card.tags, [])
        self.assertIn("Q", flashdrill.printable_html([card]))
        flashdrill.stats_report([card], {})
        pool = [card, Card("Q2", "B"), Card("Q3", "C"),
                Card("Q4", "D")]
        self.assertIsNotNone(
            flashdrill.make_multiple_choice(card, pool))

    def test_bare_string_tags_are_one_tag(self):
        card = Card("Q", "A")
        card.tags = "solo"  # post-construction mutation
        html = flashdrill.printable_html([card])
        self.assertIn("#solo", html)
        self.assertNotIn("#s #o", html)
        self.assertIn("solo", flashdrill.export_cards(
            [card], "csv"))
        self.assertIn("solo", flashdrill.export_cards(
            [card], "anki"))
        written = flashdrill.format_text_card(
            "Q", "A", tags="solo")
        self.assertIn("Tags: solo", written)
        for junk in (None, 123, [None, 123, "ok"]):
            card.tags = junk
            html = flashdrill.printable_html([card])
            self.assertIn("Q", html)
        card.tags = [None, 123, "ok"]
        self.assertIn("#ok", flashdrill.printable_html([card]))


class ThresholdBoundaryTests(unittest.TestCase):
    """Eligibility length caps are inclusive at the cap and
    exclusive one past it, consistently across modes."""

    def test_match_cap(self):
        at = [Card("q" * 80, "a" * 10), Card("q2", "a2")]
        over = [Card("q" * 81, "a" * 10), Card("q2", "a2")]
        self.assertEqual(flashdrill.match_board(at)["pairs"], 2)
        self.assertEqual(
            flashdrill.match_board(over)["pairs"], 1)
        self.assertEqual(
            flashdrill.test_kind_counts(at)["matching"], 2)
        self.assertEqual(
            flashdrill.test_kind_counts(over)["matching"], 1)

    def test_typed_caps(self):
        for mode, cap in (("write", 100), ("spell", 60)):
            at = Card("question?", "a" * cap)
            over = Card("question?", "a" * (cap + 1))
            self.assertEqual(
                len(flashdrill.typed_queue(
                    [at], {}, mode=mode)), 1)
            self.assertEqual(
                len(flashdrill.typed_queue(
                    [over], {}, mode=mode)), 0)

    def test_blocks_and_dictation_caps(self):
        self.assertTrue(flashdrill.blocks_eligible(
            Card("q" * 90, "a" * 40)))
        self.assertFalse(flashdrill.blocks_eligible(
            Card("q" * 91, "a" * 40)))
        self.assertFalse(flashdrill.blocks_eligible(
            Card("q" * 90, "a" * 41)))
        self.assertIsNotNone(flashdrill.dictation_plan(
            Card("q" * 200, "a" * 160)))
        self.assertIsNone(flashdrill.dictation_plan(
            Card("q" * 200, "a" * 161)))


def _naive_edit_distance(a, b):
    """Full-table OSA reference for the property test."""
    la, lb = len(a), len(b)
    table = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        table[i][0] = i
    for j in range(lb + 1):
        table[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(table[i - 1][j] + 1,
                              table[i][j - 1] + 1,
                              table[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] \
                    and a[i - 2] == b[j - 1]:
                table[i][j] = min(table[i][j],
                                  table[i - 2][j - 2] + 1)
    return table[la][lb]


class PerformanceThresholdTests(unittest.TestCase):
    def test_long_line_content(self):
        assert_fast(
            self, "segments plain 100k lines", 2.0,
            lambda: flashdrill.markdown_segments(
                "\n".join(f"line {i} plain text here"
                          for i in range(100000))))
        assert_fast(
            self, "html blank 100k lines", 2.0,
            lambda: flashdrill.markdown_to_html("\n" * 100000))
        html = assert_fast(
            self, "html list 50k lines", 3.0,
            lambda: flashdrill.markdown_to_html(
                "\n".join(f"- item {i} **b**"
                          for i in range(50000))))
        self.assertEqual(html.count("<li>"), 50000)
        self.assertEqual(html.count("</li>"), 50000)

    def test_pathological_inline_shapes(self):
        for label, source in [
                ("snake flood", "a_b_c_d_" * 30000),
                ("underscore flood", "_a_b_" * 50000),
                ("bold underscore flood", "__a__b " * 30000),
                ("unclosed link flood", "[a](x" * 50000),
                ("unclosed angle flood", "![a](<x" * 50000),
                ("angle links", "![a](<my photo (1).jpg>) "
                                * 10000)]:
            with self.subTest(label=label):
                html = assert_fast(
                    self, label, 2.0,
                    lambda s=source:
                    flashdrill.markdown_to_html(s))
                self.assertTrue(html)

    def test_edit_distance_long_near_identical(self):
        self.assertEqual(assert_fast(
            self, "edit_distance 5k one slip", 1.0,
            lambda: flashdrill.edit_distance(
                "a" * 5000, "a" * 4999 + "b")), 1)
        self.assertEqual(assert_fast(
            self, "edit_distance 5k middle slip", 1.0,
            lambda: flashdrill.edit_distance(
                "x" * 2500 + "a" + "y" * 2500,
                "x" * 2500 + "b" + "y" * 2500)), 1)

    def test_edit_distance_matches_naive_reference(self):
        rng = random.Random(382)
        alphabet = "abc"
        for _ in range(300):
            a = "".join(rng.choice(alphabet)
                        for _ in range(rng.randrange(12)))
            b = "".join(rng.choice(alphabet)
                        for _ in range(rng.randrange(12)))
            self.assertEqual(
                flashdrill.edit_distance(a, b),
                _naive_edit_distance(a, b), (a, b))
            for limit in (0, 1, 3):
                self.assertEqual(
                    flashdrill.edit_distance(a, b, limit=limit),
                    min(_naive_edit_distance(a, b), limit + 1),
                    (a, b, limit))

    def test_printable_long_cards(self):
        big = [Card(f"Q{i} " + "word " * 200,
                    f"A{i} " + "**bold** " * 100,
                    tags=["t"], hint="h " * 100)
               for i in range(1000)]
        html = assert_fast(
            self, "printable 1k long cards", 3.0,
            lambda: flashdrill.printable_html(big))
        self.assertIn("1000 張", html)


if __name__ == "__main__":
    unittest.main()
