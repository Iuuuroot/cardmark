"""v3.10.471: print sheet re-checked.

Cloze/cover syntax inside a code span or fenced block is
the lesson itself (a card teaching the syntax), but the
print sheet rewrote it into the answer word, corrupting
the card.  Code stays literal now; prose still becomes
plain words.  A whitespace-only hint printed an empty
"提示 / Hint:" line.  And a relative assets/... or web
photo printed as a bare <img src> in the downloaded
standalone file, so moving the file (or printing offline)
left a broken picture with no explanation — the sheet
now counts linked images and says so in plain words.
Embedded data: photos travel with the sheet.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class CodeStaysLiteral(unittest.TestCase):
    def test_inline_code_cloze_literal_prose_words(self):
        self.assertEqual(
            flashdrill._print_text(
                "Syntax: `{{c1::Paris::city}}` and {{c1::Paris}}"),
            "Syntax: `{{c1::Paris::city}}` and Paris")

    def test_fenced_cloze_literal(self):
        self.assertEqual(
            flashdrill._print_text(
                "```\n{{c1::Paris}}\n```\n{{c1::Lyon}}"),
            "```\n{{c1::Paris}}\n```\nLyon")

    def test_inline_code_cover_literal(self):
        self.assertEqual(
            flashdrill._print_text(
                "`{{occ:1,2,3,4:heart}}` {{occ:1,2,3,4:heart}}"),
            "`{{occ:1,2,3,4:heart}}` "
            "（遮住的是：heart / covered: heart）")

    def test_mobile_mirror(self):
        self.assertIn("v3.10.471: syntax inside a code", JS)
        self.assertIn("function printLinkedImages(cards)", JS)


class HintAndLinkedImages(unittest.TestCase):
    def test_whitespace_hint_no_empty_line(self):
        sheet = flashdrill.printable_html(
            [flashdrill.Card("q", "a", hint="  \n ")])
        self.assertNotIn("提示 / Hint:", sheet)

    def test_real_hint_still_prints(self):
        sheet = flashdrill.printable_html(
            [flashdrill.Card("q", "a", hint="think")])
        self.assertIn("提示 / Hint: think", sheet)

    def test_linked_images_counted_and_disclosed(self):
        cards = [flashdrill.Card(
            "![c](assets/cat.jpg) ![w](https://x.com/a.jpg) "
            "![d](data:image/png;base64,AAA)", "a")]
        self.assertEqual(flashdrill._print_linked_images(cards), 2)
        sheet = flashdrill.printable_html(cards)
        self.assertIn("有 2 張圖片連到原檔案或網路", sheet)

    def test_embedded_only_no_note(self):
        cards = [flashdrill.Card(
            "![d](data:image/png;base64,AAA)", "a")]
        self.assertEqual(flashdrill._print_linked_images(cards), 0)
        self.assertNotIn("連到原檔案或網路",
                         flashdrill.printable_html(cards))

    def test_unsafe_src_not_counted(self):
        cards = [flashdrill.Card(
            "![x](/abs.jpg) ![y](../up.jpg)", "a")]
        self.assertEqual(flashdrill._print_linked_images(cards), 0)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
