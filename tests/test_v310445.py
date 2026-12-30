"""v3.10.445: first use in plain words, not crowded.

The phone guide's "Practise the sample" button only
dismissed the guide and started nothing.  Editing only a
sample card's answer/hint/tag kept the guide showing
(only questions were compared).  A first desktop launch
landed on a built-in example card with nothing saying it
was only an example or how to make your own cards.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310445FirstUse(unittest.TestCase):
    def test_practice_button_really_starts(self):
        js = read("mobile", "app.js")
        i = js.index('$("first-run-practice")')
        block = js[i:i + 900]
        self.assertIn('state.mode = "all"', block)
        self.assertIn("start();", block)
        self.assertIn("scrollIntoView", block)
        self.assertIn("cardmark.firstRun.v1", block)

    def test_guide_compares_whole_sample_card(self):
        js = read("mobile", "app.js")
        i = js.index("function isFirstRunSample")
        block = js[i:i + 1600]
        for needle in ("c.a !== want.a", "c.hint",
                       "c.cloze", "want.tags"):
            self.assertIn(needle, block)

    def test_guide_mentions_import_both_languages(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        self.assertIn("匯入現成的檔案", js)
        self.assertIn("匯入現成的檔案", html)
        self.assertIn("import a file you already have", js)

    def test_desktop_first_launch_says_it_is_an_example(self):
        desktop = read("flashdrill_app.py")
        for lang in ("zh", "en"):
            self.assertIn("first_run_examples",
                          app.STRINGS[lang])
        self.assertIn("這是內建範例，可以先練看看",
                      app.STRINGS["zh"]["first_run_examples"])
        self.assertIn("built-in",
                      app.STRINGS["en"]["first_run_examples"])
        i = desktop.index("def _restore_recent_or_examples")
        block = desktop[i:i + 1200]
        self.assertIn("_load_examples()", block)
        self.assertIn('self._t("first_run_examples")', block)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn(f"- **v{version} —", top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("Gemini photo cards", top, name)


if __name__ == "__main__":
    unittest.main()
