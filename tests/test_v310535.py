"""v3.10.535: language setting re-checked.

The language under 語言 / locale / ui_language survived
as an unknown key while the UI flipped back to Chinese
beside it; "en-US" / "eng" / "英文" and "zh-Hans" /
"cht" / "簡體中文" healed to Chinese or dropped; a junk
canonical language blocked a good 語言 twin; "中文"
read as English in labels and "EN" fell through checks
that only knew "en".  Any spelling counts now.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310535LanguageSetting(unittest.TestCase):
    def test_alias_keys_count(self):
        for key in ("語言", "语言", "locale", "ui_language",
                    "介面語言", "語言設定", "lang"):
            out = f.canonical_settings({key: "en-US"})
            self.assertEqual(out, {"language": "en-US"}, key)

    def test_value_spellings_count(self):
        for value in ("en-US", "en_GB", "eng", "英文", "英語",
                      "English (US)", "ＥＮ"):
            self.assertEqual(f.clean_language(value), "en",
                             value)
        for value in ("zh-Hans", "zh-CN", "cht", "chs",
                      "簡體中文", "中文（繁體）", "漢語",
                      "Chinese (Traditional)"):
            self.assertEqual(f.clean_language(value), "zh",
                             value)
        for value in ("xx", "fr", "englishman", "", None, 1):
            self.assertIsNone(f.clean_language(value), value)

    def test_junk_canonical_does_not_block_twin(self):
        out = f.canonical_settings(
            {"language": "xx", "語言": "英文"})
        self.assertEqual(out["language"], "英文")
        out = f.canonical_settings(
            {"language": "zh", "語言": "en"})
        self.assertEqual(out["language"], "zh")

    def test_labels_read_the_same_language(self):
        self.assertEqual(f._clean_language("中文"), "zh")
        self.assertEqual(f._clean_language("英文"), "en")
        self.assertEqual(f.next_review_label(1, "英文"),
                         "tomorrow")
        self.assertEqual(f.next_review_label(1, "中文"),
                         "明天")
        self.assertEqual(f.exam_elapsed_label(65, "EN"),
                         "1 min 5 sec")
        self.assertEqual(
            f.deck_cover_label("color", "sky", "en-US"),
            "Sky blue")

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
for (const v of ["en-US", "eng", "英文", "English (US)"])
  if (m.cleanLanguage(v) !== "en") throw new Error(v);
for (const v of ["zh-Hans", "cht", "簡體中文", "中文"])
  if (m.cleanLanguage(v) !== "zh") throw new Error(v);
if (m.cleanLanguage("englishman") !== null)
  throw new Error("junk");
const out = m.canonicalSettings({"語言": "en-US"});
if (out.language !== "en-US" || "語言" in out)
  throw new Error("alias " + JSON.stringify(out));
const twin = m.canonicalSettings(
  {language: "xx", locale: "英文"});
if (twin.language !== "英文") throw new Error("twin");
const healed = m.healState(
  {decks: [{name: "d", cards: []}], "語言": "en-US"});
if (healed.lang !== "en") throw new Error("state alias");
const healed2 = m.healState(
  {decks: [{name: "d", cards: []}], lang: "xx",
   locale: "英文"});
if (healed2.lang !== "en") throw new Error("state twin");
if (m.nextReviewLabel(1, "英文") !== "tomorrow")
  throw new Error("next label");
if (m.examElapsedLabel(65, "EN") !== "1 min 5 sec")
  throw new Error("exam label");
if (m.deckCoverLabel("color", "sky", "en-US") !== "Sky blue")
  throw new Error("cover label");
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
