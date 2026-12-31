"""v3.10.599: print re-checked, a phone-number / place /
file link keeps its destination on paper and a hint of
pure markup prints no empty line (plain words).

Only http/https/mailto become anchors, so
[call](tel:+886…), [map](geo:…), an ftp or relative
file link and a #anchor printed as the bare label — the
number / place / file was lost on the sheet.  A hint
written "** **" still printed an empty Hint line.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def sheet(q, a="ans", hint=""):
    return f.printable_html([f.Card(q, a, hint=hint)])


class PrintDestinationTest(unittest.TestCase):
    def test_contact_place_file_destinations_show(self):
        cases = [
            ("[call](tel:+886-912-345-678)",
             "call <span class=\"link-url\">"
             "(+886-912-345-678)</span>"),
            ("[msg](sms:+123?body=hi)",
             "msg <span class=\"link-url\">"
             "(+123?body=hi)</span>"),
            ("[map](geo:25.03,121.56)",
             "map <span class=\"link-url\">"
             "(25.03,121.56)</span>"),
            ("[file](ftp://example.com/f)",
             "file <span class=\"link-url\">"
             "(ftp://example.com/f)</span>"),
            ("[rel](docs/page.html)",
             "rel <span class=\"link-url\">"
             "(docs/page.html)</span>"),
            ("[anchor](#section)",
             "anchor <span class=\"link-url\">"
             "(#section)</span>"),
        ]
        for q, want in cases:
            self.assertIn(want, sheet(q), q)

    def test_label_already_destination_not_repeated(self):
        out = sheet("[+886 912 345 678]"
                    "(tel:+886-912-345-678)")
        self.assertIn("+886 912 345 678", out)
        self.assertNotIn('class="link-url"', out)
        out = sheet("[docs/page.html](docs/page.html)")
        self.assertNotIn('class="link-url"', out)

    def test_whole_label_destination_once(self):
        out = sheet("[**call** now](tel:+123)")
        self.assertIn(
            "<strong>call</strong> now "
            '<span class="link-url">(+123)</span>', out)
        self.assertEqual(out.count('class="link-url"'), 1)
        out = sheet("[see ![cat](assets/c.png) here]"
                    "(tel:+123)")
        self.assertIn(
            'see <img alt="cat" src="assets/c.png"> here '
            '<span class="link-url">(+123)</span>', out)
        self.assertEqual(out.count('class="link-url"'), 1)
        # Separate links keep their own destinations.
        out = sheet("[call](tel:+123) and [call](tel:+123)")
        self.assertEqual(out.count('class="link-url"'), 2)

    def test_dangerous_scheme_never_shows(self):
        for q in ("[x](javascript:alert(1))",
                  "[x](data:text/html,hi)",
                  "[x](file:///etc/passwd)",
                  "[x](vbscript:msgbox)"):
            out = sheet(q)
            self.assertNotIn('class="link-url"', out, q)
            self.assertNotIn("<a ", out, q)
        self.assertNotIn("javascript:", sheet(
            "[x](javascript:alert(1))"))
        # In-app rendering is unchanged: label only.
        self.assertEqual(
            f.markdown_to_html("[call](tel:+123)"), "call")
        # Web links still anchor and show the address.
        out = sheet("[docs](https://example.com)")
        self.assertIn(
            '<a href="https://example.com" '
            'rel="noopener noreferrer">docs</a> '
            '<span class="link-url">'
            "(https://example.com)</span>", out)

    def test_markup_only_hint_prints_no_line(self):
        for hint in ("** **", "` `", "__ __", "   "):
            self.assertNotIn(
                'class="hint"', sheet("q", "a", hint), hint)
        self.assertIn(
            'class="hint">提示 / Hint: real hint</div>',
            sheet("q", "a", "real hint"))
        # A hint that is only a phone link still shows,
        # destination included.
        self.assertIn(
            "call <span class=\"link-url\">(+123)</span>",
            sheet("q", "a", "[call](tel:+123)"))

    def test_mobile_mirror(self):
        script = """
const m = require(process.argv[1]);
const sheet = m.printableHtml([
  { q: "[call](tel:+886-912-345-678)", a: "ans" },
  { q: "[map](geo:25.03,121.56)", a: "ans" },
  { q: "[rel](docs/page.html)", a: "ans" },
  { q: "[x](javascript:alert(1))", a: "ans" },
  { q: "[+886 912 345 678](tel:+886-912-345-678)",
    a: "ans" },
  { q: "[**call** now](tel:+123)", a: "ans" },
  { q: "q", a: "a", hint: "** **" },
  { q: "q", a: "a", hint: "real hint" },
], "T", "zh");
console.log(JSON.stringify({
  sheet, inapp: m.markdownToHtml("[call](tel:+123)") }));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        got = json.loads(proc.stdout)
        out = got["sheet"]
        self.assertIn(
            "call <span class=\"link-url\">"
            "(+886-912-345-678)</span>", out)
        self.assertIn(
            "map <span class=\"link-url\">"
            "(25.03,121.56)</span>", out)
        self.assertIn(
            "rel <span class=\"link-url\">"
            "(docs/page.html)</span>", out)
        self.assertNotIn("javascript:", out)
        self.assertIn(
            "<strong>call</strong> now "
            '<span class="link-url">(+123)</span>', out)
        # tel + geo + rel + bold-call; the number-labelled
        # and javascript cards add none.
        self.assertEqual(out.count('class="link-url"'), 4)
        self.assertEqual(out.count('class="hint"'), 1)
        self.assertIn("提示 / Hint: real hint", out)
        self.assertEqual(got["inapp"], "call")

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        app = read("mobile", "app.js")
        self.assertEqual(
            app.count(f'app_version: "{version}"'), 2)
        changelog = read("CHANGELOG.md")
        self.assertIn(f"## [{version}]", changelog)
        self.assertIn("plain words", changelog)
        self.assertIn("Gemini photo cards", changelog)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("v3.10.599 — Print re-checked",
                          notes)
            self.assertNotIn("v3.10.595 —", notes)


if __name__ == "__main__":
    unittest.main()
