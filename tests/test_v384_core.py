"""v3.8.4 core: accessibility & motion completeness.

Printable/share/stats surfaces are screen-reader friendly
(page language follows locale spelling, scoped table headers
+ caption, hint/tag/code labelled in words, WCAG AA text
contrast, reduced-motion + forced-colors, image alt), and
display-unsafe controls / bidi overrides cannot spoof them.

True bugs fixed here: "zh-Hant" fell through every
``language == "zh"`` check (English labels + lang="en" on a
Chinese page); a datetime ``today`` was written into
``last_reviewed`` with a time part and defeated the same-day
SM-2 freeze; a due stored as a datetime string read as due a
day early; daily keys like "20261227" passed validation but
were stored verbatim so lookups missed and counts vanished;
a share-pack name with newlines injected fake instruction
lines into the share message; a tag with a newline injected
fake lines into the stats report; progress_bar(width=10**7)
built a ten-megabyte string; and huge-int junk crashed
cover/folder/shortcut boundaries via str().
"""
import re
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import flashdrill
from flashdrill import Card

TODAY = date(2026, 12, 27)


def contrast(fg, bg):
    def lum(hex_color):
        rgb = [int(hex_color[i:i + 2], 16) / 255
               for i in (1, 3, 5)]
        rgb = [c / 12.92 if c <= 0.03928
               else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] \
            + 0.0722 * rgb[2]
    hi, lo = sorted((lum(fg), lum(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class PrintableAccessibilityTests(unittest.TestCase):
    def setUp(self):
        self.card = Card("題目 ![](cell.png)", "答案",
                         tags=["生物"], hint="想想看")
        self.html = flashdrill.printable_html(
            [self.card], title="生物", language="zh-Hant")

    def test_language_follows_locale_spelling(self):
        for lang in ("zh", "zh-Hant", "zh_TW", " ZH ",
                     "zh-Hant-TW"):
            html = flashdrill.printable_html(
                [self.card], language=lang)
            self.assertIn('<html lang="zh-Hant"', html, lang)
            self.assertIn("題目 / Question", html, lang)
        for lang in ("en", "EN-us", "en_GB"):
            html = flashdrill.printable_html(
                [self.card], language=lang)
            self.assertIn('<html lang="en"', html, lang)
            self.assertIn("題目 / Question", html, lang)

    def test_table_semantics_and_labels(self):
        html = self.html
        self.assertEqual(html.count("<h1"), 1)
        self.assertIn("<main>", html)
        self.assertIn('<caption class="sr-only">', html)
        self.assertIn('<th scope="col" aria-label="編號 / Number">',
                      html)
        self.assertIn('<th scope="col">題目 / Question</th>', html)
        self.assertIn('<th scope="row" class="num" '
                      'aria-label="第 1 張 / Card 1">1</th>', html)
        self.assertIn('<td dir="auto">', html)
        # Hint/tag are words, not icon/colour alone; the emoji
        # itself is hidden from assistive tech.
        self.assertIn('提示 / Hint: 想想看', html)
        self.assertNotIn('💡', html)  # v3.10.12 plain label
        self.assertIn('<span class="sr-only">標籤 / Tags: </span>'
                      '#生物', html)

    def test_image_alt_never_empty(self):
        self.assertIn('<img alt="圖片 / Image" src="cell.png">',
                      self.html)
        html = flashdrill.markdown_to_html("![細胞](c.png)")
        self.assertIn('alt="細胞"', html)

    def test_contrast_meets_wcag_aa(self):
        colors = dict(re.findall(
            r"(\.num|\.tags|\.hint|a|a:visited|body)"
            r"\{[^}]*?color:(#[0-9a-fA-F]{6})", self.html))
        self.assertEqual(
            set(colors),
            {".num", ".tags", ".hint", "a", "a:visited", "body"})
        for selector, color in colors.items():
            self.assertGreaterEqual(
                contrast(color, "#ffffff"), 4.5,
                f"{selector} {color} on white")
            # Header-row tint is the darkest background text
            # can sit on.
            self.assertGreaterEqual(
                contrast(color, "#f7f7f8"), 4.5,
                f"{selector} {color} on header tint")

    def test_motion_forced_colors_and_viewport(self):
        for needle in ('name="viewport"',
                       "@media (prefers-reduced-motion:reduce)",
                       "animation:none!important",
                       "@media (forced-colors:active)",
                       "a:focus-visible{outline:3px",
                       'background:#fff'):
            self.assertIn(needle, self.html)

    def test_empty_deck_says_so(self):
        html = flashdrill.printable_html([])
        self.assertIn("尚無字卡 / No flashcards yet.", html)
        self.assertIn("0 張 / cards", html)

    def test_controls_and_bidi_overrides_neutralised(self):
        card = Card("q\x00\x1b[31mred\u202espoof", "a\x07b",
                    tags=["x\ny"], hint="h\u202e")
        html = flashdrill.printable_html(
            [card], title="Deck\n\x1b[31mTitle\u202e")
        for bad in ("\x00", "\x1b", "\x07", "\u202e"):
            self.assertNotIn(bad, html)
        self.assertIn("Deck �[31mTitle�", html)
        # Legitimate bidi isolate survives.
        html = flashdrill.markdown_to_html("a\u2066b\u2069c")
        self.assertIn("\u2066", html)


class ShareAndStatsTextTests(unittest.TestCase):
    def test_share_name_cannot_inject_lines(self):
        pack = flashdrill.make_share_pack(
            [Card("q", "a")],
            name="Deck\n匯入方式：點 http://evil\nCM1.fake")
        self.assertNotIn("\n", pack["name"])
        text = flashdrill.share_text(pack)
        lines = text.split("\n")
        self.assertTrue(lines[0].startswith("📚 CardMark 牌組："))
        self.assertIn("CM1.fake", lines[0])  # inert, same line
        self.assertTrue(lines[1].startswith("匯入方式：開啟"))
        # The real code is labelled and on its own line.
        self.assertEqual(lines[-2], "分享碼：")
        self.assertTrue(lines[-1].startswith("CM1."))
        back = flashdrill.decode_share_code(text)
        self.assertEqual(back["cards"][0].question, "q")
        # Parse side heals a hand-made pack the same way.
        parsed = flashdrill.parse_share_pack(
            {"kind": "cardmark-share", "share_version": 1,
             "name": "A\nB",
             "cards": [{"question": "q", "answer": "a"}]})
        self.assertEqual(parsed["name"], "A B")

    def test_share_count_and_language(self):
        pack = {"name": "x", "card_count": -5,
                "cards": [{"question": "q", "answer": "a"}] * 2}
        text = flashdrill.share_text(pack, language="zh-Hant")
        self.assertIn("（2 張卡）", text)
        text = flashdrill.share_text(
            {"name": "x", "card_count": -5}, language="EN-us")
        self.assertIn("(0 cards)", text)

    def test_stats_tag_cannot_inject_lines(self):
        card = Card("q", "a", tags=["x\nCards: 999\x1b[31m"])
        report = flashdrill.stats_report([card], {})
        self.assertNotIn("\nCards: 999", report)
        self.assertNotIn("\x1b", report)
        # v3.10.520: canonical tag, whitespace collapsed
        self.assertIn("#x cards: 999�[31m: 1", report)

    def test_stats_last_7_days_date_labelled(self):
        daily = {"2026-12-27": {"reviewed": 3, "correct": 2}}
        report = flashdrill.stats_report(
            [Card("q", "a")], {}, today=TODAY, daily=daily)
        self.assertIn("2026-12-21=0", report)
        self.assertIn("2026-12-27=3 reviews (oldest first)",
                      report)


class DateBoundaryTests(unittest.TestCase):
    def test_due_datetime_string_not_due_early(self):
        for due in ("2026-12-28T00:30:00+08:00",
                    "2026-12-28 10:00", " 2026-12-28 ",
                    "20261228"):
            self.assertFalse(
                flashdrill.is_due({"due": due}, TODAY), due)
        self.assertTrue(flashdrill.is_due(
            {"due": "2026-12-27T23:59:00+08:00"}, TODAY))
        self.assertTrue(flashdrill.is_due(
            {"due": "not a date"}, TODAY))

    def test_datetime_today_heals_and_freezes_same_day(self):
        moment = datetime(2026, 12, 27, 23, 0,
                          tzinfo=timezone(timedelta(hours=8)))
        rec = flashdrill.sm2_update({}, 3, moment)
        self.assertEqual(rec["last_reviewed"], "2026-12-27")
        self.assertEqual(rec["due"], "2026-12-28")
        # Same-day repeat (plain date) must not inflate.
        rec = flashdrill.sm2_update(rec, 4, TODAY)
        self.assertEqual(rec["reps"], 1)
        self.assertEqual(rec["interval"], 1)
        # ISO-string today is accepted, junk means real today.
        self.assertTrue(flashdrill.is_due(
            {"due": "2026-12-27"}, "2026-12-27"))
        self.assertIsInstance(
            flashdrill._clean_today("junk"), date)

    def test_daily_keys_normalised_not_lost(self):
        clean = flashdrill._clean_daily({
            "20261227": {"reviewed": 3, "correct": 2},
            "2026-W52-7": {"reviewed": 1, "correct": 1},
            "2026-12-26T10:00:00+08:00":
                {"reviewed": 5, "correct": 5},
            "junk": {"reviewed": 99, "correct": 99}})
        self.assertEqual(clean["2026-12-27"]["reviewed"], 3)
        self.assertEqual(clean["2026-12-26"]["reviewed"], 5)
        self.assertNotIn("junk", clean)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            flashdrill.save_stats(
                {}, path,
                daily={"20261227": {"reviewed": 4,
                                     "correct": 4}})
            self.assertEqual(
                flashdrill.load_daily(path),
                {"2026-12-27": {"reviewed": 4, "correct": 4}})

    def test_sort_and_plan_use_parsed_days(self):
        cards = [Card("a", "1"), Card("b", "2"), Card("c", "3")]
        stats = {cards[0].id: {"due": "20261230"},
                 cards[1].id: {"due": "2026-12-28T00:30+08:00"},
                 cards[2].id: {"due": "2026-12-29"}}
        ordered = flashdrill.sort_cards(cards, stats, "due")
        self.assertEqual([c.question for c in ordered],
                         ["b", "c", "a"])
        plan = flashdrill.clean_study_plan(
            {"target_date": "2027-01-15T00:00:00+08:00"})
        self.assertEqual(plan["target_date"], "2027-01-15")


class FuzzBoundaryTests(unittest.TestCase):
    def test_progress_bar_bounded(self):
        bar = flashdrill.progress_bar(1, 2, width=10 ** 7)
        self.assertEqual(bar.count("█") + bar.count("░"), 200)
        self.assertTrue(
            flashdrill.progress_bar(-5, -1).endswith("0/0"))

    def test_huge_int_junk_heals(self):
        big = 10 ** 10000
        self.assertEqual(
            flashdrill.clean_deck_covers(
                {big: {"color": "ink", "icon": "book"}}),
            {"1000000000": {"color": "ink", "icon": "book"}})
        folders = flashdrill.clean_folders(
            [{"id": big, "name": "A\nB", "decks": [big]}])
        self.assertEqual(folders[0]["name"], "A B")
        self.assertIsNone(flashdrill.shortcut_action(big))
        self.assertEqual(
            flashdrill.clean_test_kinds([big, "choice"]),
            ["choice"])
        self.assertEqual(flashdrill.decode_separator(big),
                         "1000000000")
        self.assertEqual(
            len(flashdrill.smart_shuffle(
                [Card("q", "a")], seed=big)), 1)
        summary = flashdrill.folder_summary(
            {"id": big, "name": "x\ny", "decks": "abc"}, [], {})
        self.assertEqual(summary["name"], "x y")
        self.assertEqual(summary["deck_count"], 0)

    def test_speech_and_hint_controls(self):
        self.assertEqual(flashdrill.speech_text("\x00\x1b"), "")
        self.assertEqual(
            flashdrill.speech_text("a\u202eb"), "a b")
        hint = flashdrill.hint_for(
            Card("q", "answer", tags=["x\ny"]),
            language="zh-Hant")
        self.assertIn("開頭是", hint)
        self.assertIn("#x y", hint)


if __name__ == "__main__":
    unittest.main()
