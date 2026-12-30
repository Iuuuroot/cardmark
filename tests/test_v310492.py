"""v3.10.492: Copy/paste re-checked, pasted look-alikes
are the same text and Copy copies.

Notes pasted with full-width Ｑ：/Ａ： markers became two
fake cards in paste-split and no card in a deck file;
web-copied look-alike spaces (NBSP/thin/ideographic)
around the separator skipped the whole line; bullet /
enumeration prefixes polluted the question and full-width
＊＊bold＊＊ made no cloze card.  On the phone the Copy
share buttons opened the system share sheet instead of
copying, and cancelling it copied nothing.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310492CopyPaste(unittest.TestCase):
    def test_fullwidth_markers_are_markers(self):
        cards, _ = f.parse_text(
            "Ｑ：apple\nＡ：蘋果\nＴａｇｓ：geo\n")
        self.assertEqual(len(cards), 1)
        self.assertEqual(
            (cards[0].question, cards[0].answer, cards[0].tags),
            ("apple", "蘋果", ["geo"]))
        cards, _ = f.parse_text(
            "Ｑｕｅｓｔｉｏｎ：apple\nＡｎｓｗｅｒ：蘋果\n")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果")])
        cards, _ = f.parse_text("## Ｑ\napple\n## Ａ\n蘋果\n")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果")])

    def test_marker_lookalike_content_round_trips(self):
        card = f.Card("line1\nＱ：inner", "ans\nＡ：inner2")
        text = f.cards_to_deck_text([card])
        cards, _ = f.parse_text(text)
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [(card.question, card.answer)])

    def test_paste_split_lookalikes(self):
        cases = [
            "apple\u00a0-\u00a0蘋果",      # NBSP
            "apple\u2009—\u2009蘋果",      # thin space
            "apple\u3000-\u3000蘋果",      # ideographic
            "Ｑ：apple\nＡ：蘋果",
            "• apple - 蘋果",
            "・apple - 蘋果",
            "1、apple - 蘋果",
            "(1) apple - 蘋果",
            "① apple - 蘋果",
            "\ufeffapple\u200b - 蘋果",
        ]
        for text in cases:
            cards, skipped = f.text_to_cards(text)
            self.assertEqual(
                [(c.question, c.answer) for c in cards],
                [("apple", "蘋果")], repr(text))
            self.assertEqual(skipped, 0, repr(text))

    def test_fullwidth_bold_is_cloze(self):
        cards, skipped = f.text_to_cards(
            "＊＊apple＊＊ is a fruit")
        self.assertEqual(skipped, 0)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].answer, "apple")
        self.assertIn("[...]", cards[0].question)
        self.assertTrue(cards[0].cloze)

    def test_plain_paste_unchanged(self):
        cards, skipped = f.text_to_cards(
            "apple - 蘋果\nbanana: 香蕉\nno separator here")
        self.assertEqual(
            [(c.question, c.answer) for c in cards],
            [("apple", "蘋果"), ("banana", "香蕉")])
        self.assertEqual(skipped, 1)

    def test_mobile_mirror_and_copy_copies(self):
        app = read("mobile", "app.js")
        self.assertIn("ｑｕｅｓｔｉｏｎ", app)
        self.assertIn("prefixRe", app)
        self.assertIn(r"[\u00a0\u2000-\u200a", app)
        start = app.index("async function copyShareText")
        end = app.index("function openSharePreview")
        copy_fn = app[start:end]
        self.assertIn("navigator.clipboard.writeText", copy_fn)
        self.assertNotIn("navigator.share({", copy_fn)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
