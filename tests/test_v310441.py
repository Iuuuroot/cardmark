"""v3.10.441: read-aloud / TTS in plain words.

No voice for the card's language used to read it garbled
with the default voice and no explanation: on the phone
speakRaw set utter.lang but, when the loaded voice list
had no fitting voice, spoke anyway; an empty list (engine
still loading, common on the first tap) did the same.
Desktop Windows matched the exact culture only, so a
zh-TW card on a machine with only a zh-CN voice fell back
to the default (often English) voice, also silently.
"""
import pathlib
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310441Tts(unittest.TestCase):
    def test_windows_voice_same_language_then_explain(self):
        argv, env = app.tts_command(
            "蘋果", "zh-TW", platform="win32",
            which=lambda name: "powershell")
        script = argv[-1]
        # Exact culture first, then same primary language
        # (zh-CN can read a zh-TW card), never the default
        # voice of another language: none exits non-zero
        # so on_error shows the plain guidance.
        self.assertIn("$culture -eq $want", script)
        self.assertIn("$culture.Split('-')[0] -eq $primary",
                      script)
        self.assertIn("if (-not $picked) { exit 3 }", script)
        self.assertIn(
            "$s.SelectVoice($picked.VoiceInfo.Name)", script)
        self.assertEqual(env["CARDMARK_TTS_LANG"], "zh-TW")
        self.assertEqual(env["CARDMARK_TTS_TEXT"], "蘋果")

    def test_mobile_no_voice_says_so_in_plain_words(self):
        js = read("mobile", "app.js")
        self.assertIn("function ttsVoicePick(", js)
        self.assertIn("ttsVoicePick, ttsLanguageName,", js)
        self.assertIn('pick.state === "missing"', js)
        self.assertIn('toast(t("ttsNoVoice"', js)
        # Empty list = engine still loading: wait once for
        # voiceschanged instead of reading with the default
        # voice; a card/mode change kills the pending retry.
        self.assertIn('"voiceschanged", retry', js)
        self.assertIn("token === ttsSpeakToken", js)
        self.assertIn("ttsSpeakToken++;", js)
        # Paused engine queues silently; resume before speak.
        self.assertIn("speechSynthesis.resume()", js)
        # Plain guidance both languages, language named in
        # words, never a BCP-47 code.
        self.assertIn("這台裝置沒有{lang}語音", js)
        self.assertIn("This device has no {lang} voice", js)
        self.assertIn('ja: ["日文", "Japanese"]', js)

    def test_desktop_guidance_names_next_step(self):
        src = read("flashdrill_app.py")
        self.assertIn("到系統的語音設定加裝後再試", src)
        self.assertIn(
            "add one in the system speech settings", src)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
