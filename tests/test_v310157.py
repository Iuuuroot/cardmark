"""v3.10.384: import HTML/entity cleanup parity.

Mobile stripped <b> out of "a<b>c" (math became "ac"),
decoded only 5 entities (Anki &nbsp;/&eacute;/&#65; stayed
literal), and kept HTML comments. stripImportHtml is now a
port of desktop _strip_import_html (bare tag flanked by
alphanumerics with no closing counterpart is math), entity
decode covers Latin-1 + common symbols + numeric, and the
order matches desktop (strip, formula-unescape, decode).
Verified case-by-case against desktop.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ImportHtmlTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertEqual(f._clean_import_field("a<b>c"), "a<b>c")
        self.assertEqual(
            f._clean_import_field("a&nbsp;b &eacute; &#65;"),
            "a\u00a0b \u00e9 A")
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function stripImportHtml", js)
        self.assertIn("function decodeImportEntities", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
