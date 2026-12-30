"""v3.10.478: read-aloud re-checked, every script its own voice.

Only Han / kana / Hangul syllables were recognised, so
Bopomofo, halfwidth kana, Hangul jamo, extension Han and
every other script (Cyrillic, Greek, Hebrew, Arabic, Thai,
Devanagari…) fell through to en-US: the English voice
garbled it and the plain "no voice for this language" note
never fired, because an English voice exists.  Script now
decides the language on phone and desktop, Latin marker
letters (ñ/ß/ğ/đ…) name their language too, and macOS
``say`` gets the standard voice for the language — or an
honest unavailable instead of the default voice misreading.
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


CASES = {
    "ㄅㄆㄇㄈ": "zh-TW",          # Bopomofo
    "\U00020000\U00020001": "zh-TW",  # extension Han
    "ﾃｽﾄ": "ja-JP",              # halfwidth kana
    "東京大学の学生": "ja-JP",    # kanji + kana
    "ㄱㄴㄷ": "ko-KR",             # Hangul jamo
    "Привет": "ru-RU",
    "Привіт": "uk-UA",            # Ukrainian і
    "Καλημέρα": "el-GR",
    "שלום": "he-IL",
    "مرحبا": "ar-SA",
    "سلام پسر": "fa-IR",          # Persian پ
    "สวัสดี": "th-TH",
    "नमस्ते": "hi-IN",
    "¡Hola! ¿Cómo estás?": "es-ES",
    "Straße": "de-DE",
    "café": "en-US",              # é alone stays English
    "台灣最高的山": "zh-TW",
    "What is HTTP?": "en-US",
    "ありがとう": "ja-JP",
    "안녕하세요": "ko-KR",
    "apple 蘋果": "zh-TW",        # script beats Latin gloss
    "123": "en-US",
}


class V310478SpeechLanguage(unittest.TestCase):
    def test_script_decides_language(self):
        for text, tag in CASES.items():
            self.assertEqual(
                f.detect_speech_language(text), tag, text)

    def test_mobile_mirror_agrees(self):
        code = (
            "const m = require(%s);"
            "const cases = %s;"
            "console.log(JSON.stringify(cases.map("
            "  (s) => m.detectSpeechLanguage(s))));"
            "console.log(m.ttsLanguageName('ru-RU', 'zh'));"
            "console.log(m.ttsLanguageName('th-TH', 'en'));"
        ) % (json.dumps(str(ROOT / "mobile" / "app.js")),
             json.dumps(list(CASES), ensure_ascii=False))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        lines = out.stdout.strip().splitlines()
        self.assertEqual(json.loads(lines[0]),
                         list(CASES.values()))
        # No-voice note names the language in plain words.
        self.assertEqual(lines[1], "俄文")
        self.assertEqual(lines[2], "Thai")

    def test_macos_voice_per_language_or_honest_none(self):
        which = lambda name: "/usr/bin/" + name
        argv, _ = app.tts_command(
            "Привет", "ru-RU", platform="darwin", which=which)
        self.assertEqual(argv[:3], ["say", "-v", "Milena"])
        argv, _ = app.tts_command(
            "hello", "en-US", platform="darwin", which=which)
        self.assertNotIn("-v", argv)
        # No standard macOS voice: unavailable (caller
        # explains) instead of the default voice garbling.
        self.assertIsNone(app.tts_command(
            "হ্যালো", "bn-IN", platform="darwin", which=which))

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
