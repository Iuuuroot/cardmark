"""v3.10.547: accessibility re-checked, what the screen
reader hears is what is on screen (plain words).

Rolling dashboard/stats numbers carried their value as
aria-label on a generic <strong>/<span> — ignored by
assistive tech — while every visual child was
aria-hidden, so the numbers were silent.  Theme swatches
read "Aa 字卡 開始 <theme>" because the preview sample
text rode into the accessible name.  The exam sheet
focused the count box even when only the minutes were
invalid and neither box carried aria-invalid or a
description; the plan sheet's bad date never focused its
field; goal/retention/quota errors were toast-only; and
the photo tools/stage had no labels at all.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ExamErrorFieldTest(unittest.TestCase):
    def test_desktop_field(self):
        self.assertEqual(
            app.exam_error_field("20", "9999", 30),
            "exam_minutes")
        self.assertEqual(
            app.exam_error_field("99", "10", 30), "exam_count")
        self.assertEqual(
            app.exam_error_field("x", "y", 30), "exam_count")
        self.assertEqual(
            app.exam_error_field("20", "0.5", 30),
            "exam_minutes")
        self.assertEqual(
            app.exam_error_field("20", "nan", 30),
            "exam_minutes")
        self.assertIsNone(app.exam_error_field("20", "10", 30))
        # Junk available heals to 1 like parse_exam_config.
        self.assertEqual(
            app.exam_error_field("2", "10", None), "exam_count")
        self.assertIsNone(app.exam_error_field("1", "10", None))

    def test_phone_mirror(self):
        out = subprocess.run(
            ["node", "-e",
             "const m=require('./mobile/app.js');"
             "console.log(JSON.stringify(["
             "m.parseExamConfig('20','9999',30).errorField,"
             "m.parseExamConfig('99','10',30).errorField,"
             "m.parseExamConfig('20','10',30).errorField]))"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout),
                         ["minutes", "count", None])


class WiringTest(unittest.TestCase):
    def test_roll_number_sr_only(self):
        src = read("mobile", "app.js")
        self.assertIn('sr.className = "sr-only"', src)
        self.assertNotIn(
            'el.setAttribute("aria-label", value)', src)
        self.assertIn(".sr-only{", read("mobile", "style.css"))

    def test_theme_name(self):
        src = read("mobile", "app.js")
        self.assertIn(
            'b.setAttribute("aria-label", '
            'th[en ? "en" : "zh"])', src)
        self.assertIn(
            'theme-preview" aria-hidden="true"', src)

    def test_form_invalid_marks(self):
        src = read("mobile", "app.js")
        for needle in (
                '$("plan-target").setAttribute('
                '"aria-invalid", "true")',
                '$("goal-input").setAttribute('
                '"aria-invalid", "true")',
                '"scheduler-retention").setAttribute(',
                'parsed.errorField === "minutes"'):
            self.assertIn(needle, src)
        html = read("mobile", "index.html")
        self.assertEqual(
            html.count('aria-describedby="exam-hint"'), 2)
        desktop = read("flashdrill_app.py")
        self.assertIn("entries[field or \"exam_count\"]"
                      ".focus_set()", desktop)

    def test_photo_labels_both_languages(self):
        src = read("mobile", "app.js")
        for key in ("ariaPhotoTools", "ariaDrawTools",
                    "ariaPhotoPreview"):
            self.assertEqual(src.count(key + ":"), 2, key)
        html = read("mobile", "index.html")
        for key in ("ariaPhotoTools", "ariaDrawTools",
                    "ariaPhotoPreview"):
            self.assertIn('data-i18n-aria="%s"' % key, html)
        # v3.10.576: preview named once, canvas decoration.
        self.assertIn('id="photo-canvas" aria-hidden="true"',
                      html)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        version = f.__version__
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            version)
        self.assertIn('version = "%s"' % version,
                      read("pyproject.toml"))
        self.assertIn('cardmark-v%s' % version,
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                'app_version: "%s"' % version), 2)
        self.assertIn("## [%s]" % version,
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            top = [line for line in notes.splitlines()
                   if "- **v" in line][0]
            self.assertIn("v%s —" % version, top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
