"""v3.10.555: print re-checked, the sheet shows the
card the way it reads.

Cover syntax taught in code vanished, web-copy line
separators printed as � / glued lines, a plain address
label was repeated in full, a tall hint/photo row kept
break-inside:avoid, and one card read "1 cards".
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class PrintRecheckTest(unittest.TestCase):
    def test_code_cover_syntax_stays_literal(self):
        html = f.printable_html([
            f.Card("`{{occ:1,2,3,4:cat}}`", "x"),
            f.Card("```\n{{occ:1,2,3,4:cat}}\n```", "x"),
            f.Card("photo {{occ:1,2,3,4:cat}} end", "x")])
        self.assertEqual(
            html.count("{{occ:1,2,3,4:cat}}"), 2)
        self.assertIn("遮住的是：cat", html)
        self.assertNotIn(
            "occ:", f.markdown_to_html(
                "{{occ:1,2,3,4:heart}} x"))

    def test_web_copy_separators_break_lines(self):
        html = f.printable_html([f.Card(
            "- one\u0085- two\u2028- three",
            "a\vb\fc\u001dd")])
        self.assertIn("<li>• one</li><li>• two</li>", html)
        self.assertIn("a<br>b<br>c<br>d", html)
        self.assertNotIn("\ufffd", html)
        fence = f.printable_html([f.Card(
            "```\u2028{{c1::Paris}}\u2028```", "x")])
        self.assertIn("<code>{{c1::Paris}}", fence)
        # A linked photo inside such a fence is code,
        # not a missing picture.
        self.assertEqual(f._print_linked_images([f.Card(
            "```\u2028![a](assets/a.png)\u2028```",
            "x")]), 0)

    def test_plain_address_label_not_repeated(self):
        html = f.printable_html([f.Card(
            "[example.com](https://example.com) "
            "[Example.COM/](https://example.com) "
            "[docs](https://e.com/d)",
            "[me@e.com](mailto:ME@e.com) "
            "[http://e.com](https://e.com)")])
        self.assertNotIn("(https://example.com)", html)
        self.assertNotIn("(ME@e.com)", html)
        # A different label / scheme still shows.
        self.assertIn("(https://e.com/d)", html)
        self.assertIn("(https://e.com)", html)

    def test_tall_rows_may_break_and_counts_agree(self):
        photos = " ".join(
            f"![p{i}](assets/{i}.png)" for i in range(10))
        html = f.printable_html([
            f.Card(photos, "x"),
            f.Card("q", "a", hint="\n".join(
                f"line{i}" for i in range(40)))])
        self.assertEqual(html.count('<tr class="long">'), 2)
        self.assertIn("2 張 / cards", html)
        one = f.printable_html(
            [f.Card("![p](assets/p.png)", "x")])
        self.assertIn("1 張 / card</p>", one)
        self.assertIn("1 image links to", one)
        self.assertNotIn("image(s)", one)

    def test_mobile_mirror(self):
        self.assertIn(
            "mobile v3.10.555 print tests OK",
            read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const html = m.printableHtml([
  { q: "`{{occ:1,2,3,4:cat}}`",
    a: "[example.com](https://example.com)" },
  { q: "- one\\u0085- two", a: "x\\vy" }]);
console.log(JSON.stringify({
  code: html.includes("<code>{{occ:1,2,3,4:cat}}</code>"),
  repeated: html.includes("(https://example.com)"),
  list: html.includes("<li>• one</li><li>• two</li>"),
  breaks: html.includes("x<br>y"),
  count: html.includes("2 張 / cards"),
}));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "code": True, "repeated": False, "list": True,
            "breaks": True, "count": True})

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
