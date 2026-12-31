"""v3.10.390: add/edit card plain-words guards — empty field
named + focused, duplicate question warns once (mobile +
desktop)."""
import pathlib
import unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
class V310390(unittest.TestCase):
    def test_card_form_problem_names_field(self):
        self.assertEqual(f.card_form_problem("", "a"), "question")
        self.assertEqual(f.card_form_problem("  ", "a"), "question")
        self.assertEqual(f.card_form_problem("q", ""), "answer")
        self.assertEqual(f.card_form_problem("q", " \n"), "answer")
        self.assertEqual(f.card_form_problem("", ""), "question")
        self.assertIsNone(f.card_form_problem("q", "a"))
    def test_find_duplicate_question(self):
        a = f.Card("Apple?", "蘋果", source="d.md", line=1)
        b = f.Card("Banana?", "香蕉", source="d.md", line=5)
        # Case/punctuation/markdown differences still duplicate.
        self.assertIs(f.find_duplicate_question([a, b], "apple"),
                      a)
        self.assertIs(f.find_duplicate_question(
            [a, b], "**Banana**"), b)
        self.assertIsNone(f.find_duplicate_question(
            [a, b], "Cherry?"))
        self.assertIsNone(f.find_duplicate_question([a, b], ""))
        self.assertIsNone(f.find_duplicate_question([], "Apple?"))
        # Editing itself never warns; another copy still does.
        self.assertIsNone(f.find_duplicate_question(
            [a, b], "Apple?", exclude=a))
        copy = f.Card("Apple?", "蘋果2", source="d.md", line=9)
        self.assertIs(f.find_duplicate_question(
            [a, copy], "Apple?", exclude=a), copy)
    def test_plain_wording_both_platforms(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        for text in ("還沒填題目", "還沒填答案",
                     "已經有一張一樣的題目",
                     "再按一次儲存"):
            self.assertIn(text, js)
            self.assertIn(text, app)
        # Mobile: specific toast + focus, duplicate guard wired.
        self.assertIn('t(qEmpty ? "requiredQ" : "requiredA")', js)
        self.assertIn('markFieldInvalid(qEmpty ? "f-q" : "f-a")', js)
        self.assertIn("dupWarned", js)
        self.assertIn('toast(t("duplicateCard"))', js)
        # Photo/occlusion side counts as filled.
        self.assertIn("hasOcc", js)
        # Desktop: core helpers actually called in add + edit.
        self.assertGreaterEqual(
            app.count("flashdrill.card_form_problem"), 2)
        self.assertGreaterEqual(
            app.count("flashdrill.find_duplicate_question"), 2)
        self.assertIn("duplicate_card_warn", app)
    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))
if __name__ == "__main__":
    unittest.main()
