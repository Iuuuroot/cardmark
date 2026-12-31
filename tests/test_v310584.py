"""v3.10.584: print re-checked, a photo or bold words
inside a link print as the link and its address shows
once (plain words).

[![cat](assets/cat.png)](https://...) and
[**docs**](https://...) printed as literal syntax on
the desktop sheet while the phone rendered them, and
the linked-image warning counted a photo that never
printed.  A tag stored as "# #food" printed ##food.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def card(q, a="ans", tags=()):
    return f.Card(q, a, list(tags), "", 0, False, "")


class LinkedLabelPrintTest(unittest.TestCase):
    def test_linked_photo_prints_as_link(self):
        sheet = f.printable_html([card(
            "[![cat](assets/cat.png)]"
            "(https://example.com)")])
        self.assertIn(
            '<a href="https://example.com" '
            'rel="noopener noreferrer">'
            '<img alt="cat" src="assets/cat.png"></a> '
            '<span class="link-url">'
            "(https://example.com)</span>", sheet)
        self.assertNotIn("![cat]", sheet)
        # The warning now counts a photo that prints.
        self.assertIn('class="linked"', sheet)
        self.assertEqual(sheet.count("<img "), 1)

    def test_photo_and_words_one_link_address_once(self):
        sheet = f.printable_html([card(
            "[see ![cat](assets/cat.png) here]"
            "(https://example.com)")])
        self.assertIn(
            '>see <img alt="cat" src="assets/cat.png"> '
            "here</a>", sheet)
        self.assertEqual(
            sheet.count('class="link-url"'), 1)

    def test_bold_italic_code_labels(self):
        sheet = f.printable_html([card(
            "[**bold** and *it*](https://example.com)")])
        self.assertIn(
            "><strong>bold</strong> and <em>it</em></a>",
            sheet)
        self.assertEqual(
            sheet.count('class="link-url"'), 1)
        self.assertIn(
            "><code>a]b</code></a>",
            f.markdown_to_html(
                "[`a]b`](https://example.com)"))

    def test_bold_address_not_repeated(self):
        sheet = f.printable_html([card(
            "[**https://example.com**]"
            "(https://example.com)")])
        self.assertIn(
            "><strong>https://example.com</strong></a>",
            sheet)
        self.assertNotIn('class="link-url"', sheet)

    def test_plain_and_nested_links_unchanged(self):
        self.assertEqual(
            f.markdown_to_html("[docs](https://x.example)"),
            '<a href="https://x.example" '
            'rel="noopener noreferrer">docs</a>')
        # A nested link stays literal inside the outer one;
        # an unsafe scheme never becomes a link.
        html = f.markdown_to_html(
            "[see [docs](https://a.example)]"
            "(https://b.example)")
        self.assertIn('href="https://b.example"', html)
        self.assertNotIn('href="https://a.example"', html)
        self.assertNotIn(
            "<a ", f.markdown_to_html(
                "[x](javascript:alert(1))"))
        # Separate links keep their own addresses.
        sheet = f.printable_html([card(
            "[a](https://x.example) and "
            "[b](https://x.example)")])
        self.assertEqual(
            sheet.count('class="link-url"'), 2)

    def test_tag_hash_space_hash_one_hash(self):
        sheet = f.printable_html([card(
            "q", tags=["# #food", "＃ ＃food", "#"])])
        self.assertIn("> #food</div>".replace(" ", ""), sheet)
        self.assertNotIn("##food", sheet)
        self.assertNotIn("#＃food", sheet)

    def test_mobile_mirror(self):
        script = """
const m = require(process.argv[1]);
const sheet = m.printableHtml([
  { q: "[![cat](assets/cat.png)](https://example.com)",
    a: "ans", tags: ["# #food"] },
  { q: "[**https://example.com**](https://example.com)",
    a: "ans", tags: [] },
], "T", "zh");
console.log(JSON.stringify({ sheet }));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        sheet = json.loads(proc.stdout)["sheet"]
        self.assertIn('<img class="card-img" alt="cat"', sheet)
        self.assertIn('class="linked"', sheet)
        self.assertIn("#food</div>", sheet)
        self.assertNotIn("##food", sheet)
        # Only the linked photo shows its address; the
        # bold address label is not repeated.
        self.assertEqual(sheet.count('class="link-url"'), 1)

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
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
