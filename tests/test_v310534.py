"""v3.10.534: read-aloud settings re-checked.

The rate written the way it reads ("65%" / full-width /
"x0.65" / the displayed 慢速 label) healed to normal
speed, a negative rate clamped to the floor on desktop
while the phone healed it to normal, and the language
written "zh_TW" / "zh-Hant" / "中文" found no macOS
voice beside the voice that fits (junk/missing crashed
or rode into the engine).  On the phone a zh-Hant voice
lost to a zh-CN voice listed first and the device
default lost to a novelty voice.  Czech/Urdu/Pashto/
Macedonian/Serbian/Kazakh and other distinctive-letter
cards also read as English/Russian/Persian.  Any
spelling counts now, phone and desktop; junk still
counts as junk.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310534ReadAloudSettings(unittest.TestCase):
    def test_rate_spellings_count(self):
        for value in ("65%", "６５％", "65 percent",
                      "０．６５", "x0.65", "0.65x",
                      "0.65倍", "慢速", "慢速重播",
                      "Slow", "slow replay", 0.65):
            self.assertEqual(f.clean_speech_rate(value),
                             0.65, repr(value))
        self.assertEqual(f.clean_speech_rate("150%"), 1.5)
        self.assertEqual(f.clean_speech_rate("正常"), 1.0)
        # Bare numbers still clamp like before.
        self.assertEqual(f.clean_speech_rate(99), 1.5)
        self.assertEqual(f.clean_speech_rate(0.01), 0.6)

    def test_rate_junk_is_normal_both_ends(self):
        for junk in (True, "fast", float("nan"),
                     float("inf"), None, 0, -1, "-65%",
                     "", [], {}):
            self.assertEqual(f.clean_speech_rate(junk),
                             1.0, repr(junk))

    def test_language_spellings_count(self):
        for value in ("zh_TW", "ZH-tw", "zh-Hant",
                      "zh-Hant-TW", "zh", "中文",
                      "繁體中文", "chinese", "zh－TW"):
            self.assertEqual(f.clean_speech_language(value),
                             "zh-TW", repr(value))
        self.assertEqual(
            f.clean_speech_language("zh-Hans-CN"), "zh-CN")
        self.assertEqual(
            f.clean_speech_language("简体中文"), "zh-CN")
        self.assertEqual(
            f.clean_speech_language("english"), "en-US")
        self.assertEqual(
            f.clean_speech_language("en_GB"), "en-GB")
        self.assertEqual(
            f.clean_speech_language("日文"), "ja-JP")
        self.assertEqual(
            f.clean_speech_language("sr-Latn"), "sr-Latn")
        for junk in ("junk language", "", None, 3, True):
            self.assertIsNone(
                f.clean_speech_language(junk), repr(junk))

    def test_distinctive_letters_name_the_language(self):
        cases = {
            "čau": "cs-CZ", "Þetta": "is-IS",
            "ħello": "mt-MT", "ģimene": "lv-LV",
            "ėriukas": "lt-LT", "São": "pt-PT",
            "ŵyn": "cy-GB", "ĉielo": "eo",
            "Ѓорѓи": "mk-MK", "Ђорђе": "sr-RS",
            "Қазақ": "kk-KZ", "اردو ٹھیک": "ur-PK",
            "پښتو ښه": "ps-AF", "سلام پسر": "fa-IR",
            "café": "en-US",
        }
        for text, tag in cases.items():
            self.assertEqual(
                f.detect_speech_language(text), tag, text)

    def test_desktop_command_canonicalises(self):
        which = lambda name: "/usr/bin/" + name
        for lang in ("zh_TW", "zh-Hant", "中文", "zh",
                     "junk", None, ""):
            argv, _ = app.tts_command(
                "蘋果", lang, platform="darwin", which=which)
            self.assertEqual(argv[:3],
                             ["say", "-v", "Mei-Jia"], repr(lang))
        argv, _ = app.tts_command(
            "hello", "en_GB", platform="darwin", which=which)
        self.assertEqual(argv[:3], ["say", "-v", "Daniel"])
        argv, env = app.tts_command(
            "蘋果", "中文", platform="win32", which=which,
            rate="65%")
        self.assertEqual(env["CARDMARK_TTS_LANG"], "zh-TW")
        self.assertEqual(env["CARDMARK_TTS_RATE"], "-4")
        # No standard macOS voice stays honestly
        # unavailable instead of misreading.
        self.assertIsNone(app.tts_command(
            "হ্যালো", "bn-IN", platform="darwin",
            which=which))

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
for (const v of ["65%", "６５％", "０．６５", "x0.65",
                 "0.65倍", "慢速", "Slow"])
  if (m.cleanSpeechRate(v) !== 0.65)
    throw new Error("rate " + v);
for (const v of [true, "fast", null, 0, -1, ""])
  if (m.cleanSpeechRate(v) !== 1)
    throw new Error("junk rate " + v);
for (const v of ["zh_TW", "zh-Hant", "zh", "中文",
                 "chinese"])
  if (m.cleanSpeechLanguage(v) !== "zh-TW")
    throw new Error("lang " + v);
if (m.cleanSpeechLanguage("zh-Hans-CN") !== "zh-CN")
  throw new Error("hans");
if (m.cleanSpeechLanguage("junk language") !== null)
  throw new Error("junk lang");
if (m.detectSpeechLanguage("čau") !== "cs-CZ")
  throw new Error("czech");
if (m.detectSpeechLanguage("اردو ٹھیک") !== "ur-PK")
  throw new Error("urdu");
const hant = { lang: "zh-Hant" };
if (m.ttsVoicePick([{ lang: "zh-CN" }, hant],
                   "zh-TW").voice !== hant)
  throw new Error("hant voice wins");
const def = { lang: "en-US", default: true };
if (m.ttsVoicePick([{ lang: "en-US" }, def],
                   "en-US").voice !== def)
  throw new Error("default voice wins");
if (m.ttsVoicePick([{ lang: "zh_TW" }], "中文")
      .state !== "match")
  throw new Error("name lang pick");
if (m.ttsLanguageName("ur-PK", "zh") !== "烏爾都文")
  throw new Error("urdu name");
if (m.ttsLanguageName("中文", "en") !== "Chinese")
  throw new Error("name from name");
if (m.cleanRetention("０．９５") !== 0.95)
  throw new Error("fullwidth dot");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"- **v{v} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
