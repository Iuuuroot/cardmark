"""v3.10.400: docs match the app (README + release notes).

README used to advertise 18 themes, suspended cards
auto-restoring after 7 days, and the six deleted modes
(Write/Spell/Dictation/Test/Blocks/Sprint) as app features.
Current truth: 24 soft themes, no suspend feature, photo
cards two ways (Gemini online with key / on-device offline),
four modes only.  Guard against the stale claims returning.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310400DocsMatchApp(unittest.TestCase):
    def test_readme_current_truth_both_languages(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)

    def test_readme_no_stale_claims(self):
        readme = read("README.md")
        for stale in ("18 themes", "18 套主題",
                      "suspended cards auto-restore after 7 days",
                      "| ✍️ Write mode", "| 🔤 Spell mode",
                      "| 📝 Test generator", "| 🧱 Blocks game",
                      "| ⚡ Typing sprint",
                      "| ✍️ 書寫模式", "| 🔤 拼字模式",
                      "| 📝 測驗產生器", "| 🧱 方塊遊戲",
                      "| ⚡ 打字競速（v3.7.0）"):
            self.assertNotIn(stale, readme)

    def test_release_notes_top_is_current(self):
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn("- **v%s —" % f.__version__, top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("24 soft themes", top, name)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v, read("package.json"))
        self.assertIn('version = "%s"' % v, read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        self.assertIn('app_version: "%s"' % v,
                      read("mobile", "app.js"))
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
