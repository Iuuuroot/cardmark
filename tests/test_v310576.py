"""v3.10.576: accessibility re-checked — an Undo toast
waits while you are on it and links say they open a new
tab.

An action toast used to vanish on its timer even while
keyboard focus was on its button or the pointer was over
it.  A card link opened a new tab with no warning and an
e-mail link opened a blank tab.  Week/forecast columns
were named as one fact but their children were still read
again as fragments, and the photo editor announced the
same preview image twice (picture + drawing canvas).
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


NODE_HARNESS = r"""
const m = require(process.argv[1]);
const out = {};
out.web = m.markdownToHtml(
  "[Example](https://example.com)");
out.mail = m.markdownToHtml(
  "[mail me](mailto:a@example.com)");
out.bad = m.markdownToHtml("[x](javascript:alert(1))");
const sheet = m.printableHtml(
  [{ q: "[https://example.com](https://example.com)",
     a: "x", hint: "", tags: [] }], "T", "en");
out.printCell = (sheet.match(/<td[^>]*>[\s\S]*?<\/td>/)
  || [""])[0];
console.log(JSON.stringify(out));
"""


class V310576Accessibility(unittest.TestCase):
    def run_node(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_links_say_new_tab_mail_stays(self):
        out = self.run_node()
        self.assertIn('target="_blank"', out["web"])
        self.assertIn("opens in new tab", out["web"])
        self.assertIn("在新分頁開啟", out["web"])
        self.assertIn('href="mailto:a@example.com"', out["mail"])
        self.assertNotIn("target=", out["mail"])
        self.assertNotIn("<a ", out["bad"])
        # Print: a label that already is the address does
        # not print the address a second time just because
        # the sr-only warning rode in the link name.
        self.assertNotIn("link-url", out["printCell"])

    def test_toast_pauses_for_focus_and_pointer(self):
        js = read("mobile", "app.js")
        for needle in (
                'el.addEventListener("focusin"',
                'el.addEventListener("focusout"',
                'el.addEventListener("pointerenter"',
                'el.addEventListener("pointerleave"',
                "function pauseToastTimer()",
                "function resumeToastTimer()",
                "armToastTimer(toastHoldMs(msg, holdMs))"):
            self.assertIn(needle, js)

    def test_chart_columns_and_photo_read_once(self):
        js = read("mobile", "app.js")
        # Week + forecast children hidden behind the
        # column's one-fact name.
        self.assertEqual(
            js.count('class="week-count" aria-hidden="true"'), 2)
        self.assertEqual(
            js.count('class="week-day" aria-hidden="true"'), 2)
        html = read("mobile", "index.html")
        # Preview named once; canvas is decoration.
        self.assertEqual(
            html.count('data-i18n-aria="ariaPhotoPreview"'), 1)
        self.assertIn(
            'id="photo-canvas" aria-hidden="true"', html)
        self.assertNotIn(
            'id="photo-canvas" role="img"', html)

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
            top = [line for line in notes.splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{f.__version__} —", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)
            self.assertNotIn("v3.10.571 —", notes)


if __name__ == "__main__":
    unittest.main()
