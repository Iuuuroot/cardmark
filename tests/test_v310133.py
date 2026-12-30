"""v3.10.384: import # line precedence + inline tags.

Desktop: "# comment" + TSV rows imported ZERO cards (the
leading comment stopped the directive scan and poisoned
separator detection).  Mobile: "#hashtag question\\tanswer"
as first line was silently dropped as a header, mid-file
"# comment" warned empty-answer, and inline #tags were
harvested anywhere in the question ("apple #fruit red"
lost #fruit, "#tag question" lost #tag, #123 became a
tag, Chinese tags never harvested) even with a tags
column.  Both sides now use directive/data/comment
precedence, and mobile mirrors desktop _import_question
(trailing first-line tags only, numeric stays text,
Chinese harvests, tags column makes the question
literal).  Gemini flash-lite concurred.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ImportHashLineTests(unittest.TestCase):
    def test_desktop_comment_tab(self):
        cards, warnings = f.parse_import_text(
            "# comment\nq\ta\nq2\ta2\n")
        self.assertEqual(len(cards), 2)
        self.assertEqual(warnings, [])
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function importQuestion(question)", js)
        self.assertIn("columnsExplicit", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
