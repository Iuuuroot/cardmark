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
        readme = read("README.md")
        for needle in ("24 soft themes", "24 套柔和主題",
                       "no suspend/pause-card feature",
                       "沒有暫停字卡",
                       "Gemini auto cards", "Gemini 自動做卡",
                       "on this device (Gemini first when linked)",
                       "本機做卡（已連結 Gemini 時先給 Gemini 做）",
                       "Four focused modes",
                       "只有四個專注模式"):
            self.assertIn(needle, readme)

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
            self.assertIn("Gemini photo cards", top, name)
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
