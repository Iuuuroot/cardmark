"""v3.10.403: read-aloud in plain words.

Mobile: tapping the speaker on a photo-only side did nothing
(speak() returned silently on empty text), and a failing
speechSynthesis engine failed in silence (no onerror).  Both
now explain with a next step; our own cancel stays silent.
Desktop: the cannot-read message dropped SAPI jargon and
gained a next step, matching mobile.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310403ReadAloud(unittest.TestCase):
    def test_mobile_empty_side_and_engine_failure_speak_up(self):
        js = read("mobile", "app.js")
        self.assertIn("function ttsErrorKind(", js)
        self.assertIn("speakableText, ttsErrorKind,", js)
        # Empty side explains instead of silent return.
        self.assertIn(
            'if (!text) { toast(t("ttsEmpty")); return; }', js)
        # Engine failure reaches the user; cancel stays silent.
        self.assertIn("utter.onerror = (event) => {", js)
        self.assertIn('ttsErrorKind(event) === "failed"', js)
        self.assertIn('toast(t("ttsFailed"))', js)
        for needle in (
                "這一面沒有文字可以唸（可能是照片卡）",
                "剛才唸不出來。先確認音量沒關，再按一次",
                "這台裝置沒有語音朗讀功能。換一台裝置",
                "No words to read on this side",
                "It could not read just now. Check the volume",
                "This device has no read-aloud voice"):
            self.assertIn(needle, js)

    def test_desktop_plain_words_no_sapi_jargon(self):
        app = read("flashdrill_app.py")
        self.assertNotIn("SAPI", app.split('"tts_unavailable"')[1]
                         .split("\n")[0])
        for needle in (
                "剛才唸不出來。先確認音量沒關，再按一次",
                "這一面沒有文字可以唸（可能是照片卡）",
                "It could not read just now. Check the volume",
                "No words to read on this side"):
            self.assertIn(needle, app)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v, read("package.json"))
        self.assertIn('version = "%s"' % v, read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v, read("mobile", "sw.js"))
        self.assertIn('app_version: "%s"' % v,
                      read("mobile", "app.js"))
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn("- **v%s —" % v, top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("Gemini photo cards", top, name)


if __name__ == "__main__":
    unittest.main()
