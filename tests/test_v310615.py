"""v3.10.615: print — titled / angle-bracket links.

A link written with an angle-bracket destination, a
quoted title, or spaces inside the parentheses printed
on the phone sheet as raw syntax (label, brackets and
title all showing, address lost), although the desktop
sheet and phone photos already read that spelling.
Phone links now read the same destination spelling:
the sheet prints the label with the address in plain
parentheses, a titled dangerous scheme still shows
only the label, and a malformed link stays literal.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def sheet(text):
    return f._print_link_urls(
        f.markdown_to_html(f._print_text(text),
                           for_print=True))


class PrintLinkSpellingTest(unittest.TestCase):
    def test_desktop_spellings_print_address(self):
        cases = {
            "[call](<tel:+886912345678>)":
                "call <span class=\"link-url\">"
                "(+886912345678)</span>",
            "[docs](https://example.com \"Guide\")":
                "(https://example.com)</span>",
            "[docs](https://example.com 'Guide')":
                "(https://example.com)</span>",
            "[docs](<https://example.com/a b> \"Guide\")":
                "(https://example.com/a%20b)</span>",
            "[docs]( https://example.com )":
                "(https://example.com)</span>",
            "[file](<notes/my file.pdf>)":
                "file <span class=\"link-url\">"
                "(notes/my file.pdf)</span>",
            "[call](tel:+886912 \"Mom\")":
                "call <span class=\"link-url\">"
                "(+886912)</span>",
        }
        for text, want in cases.items():
            self.assertIn(want, sheet(text), text)
            self.assertNotIn("[docs]", sheet(text), text)

    def test_dangerous_titled_shows_label_only(self):
        self.assertEqual(
            sheet('[docs](javascript:alert(1) "x")'),
            "docs")

    def test_malformed_stays_literal(self):
        for text in ("[x](<>)",
                     "[docs](https://example.com "
                     "\"Guide\" extra)",
                     "[docs](https://example.com (Guide))"):
            self.assertNotIn("<a href=", sheet(text), text)
            self.assertIn("[", sheet(text), text)

    def test_printable_sheet_carries_address(self):
        html = f.printable_html(
            [f.Card('[docs](<https://example.com/a b> '
                    '"Guide")', "a", [], "", 0, False, "")])
        self.assertIn("(https://example.com/a%20b)", html)
        self.assertNotIn("Guide", html)

    def test_mobile_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("v3.10.615", js)
        self.assertIn('html.startsWith("&lt;", i)', js)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0,
                         out.stderr[-2000:])
        self.assertIn("mobile v3.10.615 print tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{version} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.610 —", notes)


if __name__ == "__main__":
    unittest.main()
