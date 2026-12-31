"""Copy/paste re-checked: pasted notes read the way
they look, and Copy tells the truth.

The separator split used priority order, so a colon
card with a hyphen inside the answer split at the
hyphen; a bold term beside a separator became a cloze
blank; Q:/A: copied inside a list became two fake
cards; a pasted Markdown table made no cards; look-
alike separators and CR/Unicode line breaks glued or
skipped lines; quote/checkbox/heading furniture
polluted questions.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def pairs(text):
    cards, skipped = f.text_to_cards(text)
    return [(c.question, c.answer) for c in cards], skipped


class CopyPasteAgain(unittest.TestCase):
    def test_earliest_separator_splits(self):
        self.assertEqual(
            pairs("apple: 蘋果 - fruit"),
            ([("apple", "蘋果 - fruit")], 0))
        self.assertEqual(
            pairs("apple：蘋果 - fruit"),
            ([("apple", "蘋果 - fruit")], 0))
        self.assertEqual(
            pairs("term = value: note"),
            ([("term", "value: note")], 0))
        self.assertEqual(
            pairs("apple - 蘋果: fruit"),
            ([("apple", "蘋果: fruit")], 0))

    def test_wrapped_term_is_not_cloze(self):
        for text in ("**apple** - 蘋果", "apple - **蘋果**",
                     "`apple` - 蘋果",
                     "[apple](https://x) - 蘋果",
                     "＊＊apple＊＊：蘋果"):
            self.assertEqual(
                pairs(text), ([("apple", "蘋果")], 0), text)
        cards, skipped = f.text_to_cards(
            "**apple** is a fruit")
        self.assertEqual(skipped, 0)
        self.assertTrue(cards[0].cloze)
        self.assertEqual(cards[0].answer, "apple")

    def test_list_qa_and_furniture(self):
        self.assertEqual(
            pairs("- Q: apple\n- A: 蘋果"),
            ([("apple", "蘋果")], 0))
        self.assertEqual(
            pairs("1. Q: apple\n2. A: 蘋果"),
            ([("apple", "蘋果")], 0))
        for text in ("> apple - 蘋果",
                     "- [ ] apple - 蘋果",
                     "# Vocabulary\napple - 蘋果"):
            self.assertEqual(
                pairs(text), ([("apple", "蘋果")], 0), text)

    def test_table_rows_are_cards(self):
        text = ("| Term | Definition |\n|---|---|\n"
                "| apple | 蘋果 |\n| **banana** | 香蕉 |")
        self.assertEqual(
            pairs(text),
            ([("apple", "蘋果"), ("banana", "香蕉")], 0))

    def test_lookalike_separators_and_breaks(self):
        for text in ("apple→蘋果", "apple ⇒ 蘋果",
                     "apple － 蘋果", "apple − 蘋果",
                     "apple\u2060 - 蘋果",
                     "apple\u00ad - 蘋果"):
            self.assertEqual(
                pairs(text), ([("apple", "蘋果")], 0),
                repr(text))
        self.assertEqual(
            pairs("apple - 蘋果\rbanana - 香蕉"),
            ([("apple", "蘋果"), ("banana", "香蕉")], 0))
        self.assertEqual(
            pairs("apple - 蘋果\u2028banana - 香蕉"),
            ([("apple", "蘋果"), ("banana", "香蕉")], 0))

    def test_mobile_mirror_and_copy_truth(self):
        app = read("mobile", "app.js")
        self.assertIn("splitLine", app)
        self.assertIn("tableCells", app)
        self.assertIn("box.readOnly = true", app)
        self.assertIn("setSelectionRange", app)
        desktop = read("flashdrill_app.py")
        self.assertIn("share_copy_failed", desktop)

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
