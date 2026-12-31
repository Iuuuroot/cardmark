"""v3.10.442: print / save as PDF in plain words.

Cloze cards printed their raw syntax (``{{c1::Paris::city}}``
in the question cell, answer cell blank) and a photo cover's
label vanished with its syntax.  The phone print page had
also drifted from desktop: double list markers, a fenced
code block blowing the page wide, a raw multi-line title,
"zh-Hant" read as English, junk entries crashing export.
Empty decks stay blocked with plain guidance on both.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310442Print(unittest.TestCase):
    def test_cloze_prints_answer_word_not_syntax(self):
        html = f.printable_html([f.Card(
            question="The capital is {{c1::Paris::city}}",
            answer="")])
        self.assertIn("The capital is Paris（提示 / hint: city）",
                      html)
        self.assertNotIn("{{c1", html)
        self.assertEqual(f._print_text("{{Paris}} is capital"),
                         "Paris is capital")
        self.assertEqual(f._print_text("{{c2::a::b::c}}"),
                         "a（提示 / hint: b c）")
        # Unclosed braces are ordinary text, kept as typed.
        self.assertEqual(f._print_text("plain {{not cloze"),
                         "plain {{not cloze")
        self.assertEqual(f._print_text("no syntax"), "no syntax")

    def test_cover_prints_what_it_hid(self):
        html = f.printable_html([f.Card(
            question="![x](data:image/png;base64,AA) "
                     "{{occ:1,2,3,4:heart}}",
            answer="心臟")])
        self.assertIn("（遮住的是：heart / covered: heart）", html)
        self.assertNotIn("{{occ", html)
        self.assertEqual(f._print_text("{{occ:1,2,3,4}}"),
                         "（照片遮蓋 / photo cover）")
        # Malformed cover syntax never prints raw either.
        self.assertEqual(f._print_text("{{occ:bad}} x"),
                         "（照片遮蓋 / photo cover） x")

    def test_hint_and_answer_sides_too(self):
        html = f.printable_html([f.Card(
            question="q", answer="{{c1::Paris}}",
            hint="{{c1::city}}")])
        self.assertNotIn("{{c1", html)
        self.assertIn("提示 / Hint: city", html)

    def test_mobile_print_page_aligned(self):
        js = read("mobile", "app.js")
        i = js.index("function printText(")
        block = js[i:i + 13000]  # v3.10.501 print helpers sit between
        self.assertIn("遮住的是", block)
        self.assertIn("提示 / hint:", block)
        # Junk / non-list / title / language hardening.
        self.assertIn("Array.isArray(cards)", block)
        # v3.10.501: sliced by character, not UTF-16 unit.
        self.assertIn("].slice(0, 200).join(\"\")", block)
        # v3.10.541: language read the way it reads
        # (簡體中文 / cht), not just the primary subtag.
        self.assertIn('cleanLanguage(sideText(', block)
        # Double-marker and wide-code fixes.
        self.assertIn("ul{list-style:none", block)
        self.assertIn("pre{white-space:pre-wrap", block)
        self.assertIn('name="viewport"', block)
        self.assertIn("printText, printLinkedImages, printProse,", js)
        # Empty deck still blocked with plain guidance.
        j = js.index('$("print-export").addEventListener')
        self.assertIn('toast(t("exportEmptyDeck"))', js[j:j + 400])

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)

if __name__ == "__main__":
    unittest.main()
