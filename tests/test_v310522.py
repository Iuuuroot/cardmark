"""v3.10.522: hint re-checked, the hint written the way
the field reads is the same hint.

Only Hint:/提示： lines were read in a deck file, so an
例句：/Example:/Sentence:/提示欄： line fell through as
answer text; a hint stored as lines or {text: ...}
restored silently gone; and a hint spelling the answer
with a look-alike letter/digit (Cyrillic а, x², ٢)
printed verbatim before reveal.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class HintMarkers(unittest.TestCase):
    def test_readable_markers_count(self):
        for marker in ("例句", "Example", "Sentence",
                       "提示欄", "ｅｘａｍｐｌｅ",
                       "**例句**"):
            cards, _ = f.parse_text(
                f"Q: apple\nA: 蘋果\n{marker}: I eat one.\n")
            self.assertEqual(len(cards), 1, marker)
            self.assertEqual(cards[0].answer, "蘋果", marker)
            self.assertEqual(cards[0].hint, "I eat one.",
                             marker)

    def test_literal_marker_line_round_trips(self):
        written = f.format_text_card(
            "q", "a\n例句: literal", hint="h")
        cards, _ = f.parse_text(written)
        self.assertEqual(cards[0].answer, "a\n例句: literal")
        self.assertEqual(cards[0].hint, "h")


class HintShapes(unittest.TestCase):
    def test_lines_and_named_dict_count(self):
        self.assertEqual(
            f._card_hint({"hint": ["think red", "on a tree"]}),
            "think red\non a tree")
        self.assertEqual(
            f._card_hint({"例句": {"text": "I eat one."}}),
            "I eat one.")
        self.assertEqual(
            f.Card("q", "a", hint=["l1", "l2"]).hint,
            "l1\nl2")
        # Blank canonical falls through to a shaped alias.
        self.assertEqual(
            f._card_hint({"hint": [], "example": ["x"]}),
            "x")
        self.assertEqual(f._card_hint({"hint": {"junk": 1}}),
                         "")


class HintLeakFold(unittest.TestCase):
    def test_lookalike_answer_does_not_leak(self):
        for answer, hint in (("Paris", "It is P\u0430ris"),
                             ("x2", "x²"),
                             ("H2O", "H₂O"),
                             ("2", "٢")):
            got = f.hint_for(
                f.Card("?", answer, hint=hint))
            self.assertNotEqual(got, hint, (answer, hint))

    def test_different_hint_still_shows(self):
        self.assertEqual(
            f.hint_for(f.Card("capital?", "Paris",
                              hint="city of light")),
            "city of light")


class MobileMirror(unittest.TestCase):
    def test_mobile_wiring(self):
        self.assertIn("提示欄|提示|例句|example", JS)
        self.assertIn("function hintText(value", JS)
        self.assertIn("const text = hintText(rec[key]);", JS)
        self.assertIn("foldLookalikes(\n    String(v", JS)

    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
