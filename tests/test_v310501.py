"""v3.10.501: print re-checked, the sheet shows what paper needs.

A link printed only its word and the address was lost on
paper; an image inside code counted as a linked photo and
warned about a picture that was never going to print; a
blank side read as a printing mistake; a row taller than a
page could not honour break-inside:avoid; look-alike tags
printed three times for one tag.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def card(q, a, **kw):
    return f.Card(question=q, answer=a, **kw)


class V310501Print(unittest.TestCase):
    def test_link_address_prints(self):
        sheet = f.printable_html([card(
            "see [docs](https://example.com/path) and "
            "[https://x.com](https://x.com) and "
            "[me](mailto:a@b.com)", "x",
            hint="ref [guide](https://example.com/guide)")])
        self.assertIn(
            '<span class="link-url">'
            "(https://example.com/path)</span>", sheet)
        self.assertIn(
            '<span class="link-url">(a@b.com)</span>', sheet)
        self.assertIn(
            '<span class="link-url">'
            "(https://example.com/guide)</span>", sheet)
        # Label already is the address: no duplicate.
        self.assertNotIn("(https://x.com)</span>", sheet)
        self.assertEqual(sheet.count('class="link-url"'), 3)

    def test_code_image_is_not_a_linked_photo(self):
        code = card("syntax `![alt](assets/pic.png)` ex", "x")
        fence = card("```\n![alt](assets/pic.png)\n```", "x",
                     hint="`![h](assets/h.png)`")
        real = card("![alt](assets/pic.png)", "x")
        self.assertEqual(f._print_linked_images([code]), 0)
        self.assertEqual(f._print_linked_images([fence]), 0)
        self.assertEqual(f._print_linked_images([real]), 1)
        self.assertNotIn("連到原檔案或網路",
                         f.printable_html([code, fence]))
        self.assertIn("有 1 張圖片連到原檔案或網路",
                      f.printable_html([real]))

    def test_blank_side_says_so_plainly(self):
        sheet = f.printable_html([card("", "")])
        self.assertIn("（沒有題目 / no question）", sheet)
        self.assertIn("（沒有答案 / no answer）", sheet)
        cloze = f.printable_html([card(
            "Capital {{c1::Paris}}?", "", cloze=True)])
        self.assertIn("Capital Paris?", cloze)
        self.assertIn(
            "（答案在題目裡 / answer is in the question）",
            cloze)
        self.assertNotIn("沒有答案", cloze)
        # A photo side is not blank.
        photo = f.printable_html([card(
            "![cat](data:image/png;base64,AAA)", "貓")])
        self.assertNotIn("沒有題目", photo)

    def test_long_row_may_break_and_tags_print_once(self):
        long_sheet = f.printable_html([card("x" * 1300, "a")])
        self.assertIn('<tr class="long">', long_sheet)
        self.assertIn("tr.long{break-inside:auto}", long_sheet)
        short = f.printable_html([card("q", "a", tags=[
            "Food", "food", "Ｆｏｏｄ", "travel"])])
        self.assertIn("<tr><th", short)
        self.assertIn("#Food #travel", short)
        self.assertNotIn("#food", short)
        self.assertNotIn("#Ｆｏｏｄ", short)

    def test_mobile_mirror_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function printProse(text)", js)
        self.assertIn("function printLinkUrls(html)", js)
        self.assertIn("function printSideVisible(html)", js)
        self.assertIn("const raw = printProse(text);", js)
        self.assertIn("printLinkUrls(\n      markdownToHtml", js)
        self.assertIn("（沒有題目 / no question）", js)
        self.assertIn("tr.long{break-inside:auto}", js)
        # Title sliced by character, not UTF-16 unit.
        self.assertIn("].slice(0, 200).join(\"\")", js)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)


if __name__ == "__main__":
    unittest.main()
