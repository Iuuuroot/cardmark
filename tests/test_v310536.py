"""v3.10.536: appearance settings re-checked.

The theme under 主題 / 外觀 / appearance survived as an
unknown key while the UI flipped back to light beside
it; "dark mode" / 深色模式 / 櫻吹雪粉主題 healed to light
or dropped; a junk canonical theme blocked a good 主題
twin; a switch written 開啟 / enabled healed off.
Any spelling counts now, phone and desktop.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310536Appearance(unittest.TestCase):
    def test_alias_keys_count(self):
        for key in ("主題", "更多主題", "外觀", "appearance",
                    "color_theme", "colourTheme"):
            out = f.canonical_settings({key: "櫻吹雪粉"})
            self.assertEqual(out, {"theme": "櫻吹雪粉"}, key)
        out = f.canonical_settings(
            {"淺色主題": "matcha", "夜晚主題": "ocean",
             "減少動畫": "開啟", "震動": False})
        self.assertEqual(out["theme_light"], "matcha")
        self.assertEqual(out["theme_dark"], "ocean")
        self.assertEqual(out["reduce_motion"], "開啟")
        self.assertIs(out["haptics"], False)

    def test_value_spellings_count(self):
        for value, want in (
                ("dark mode", "night"), ("深色模式", "night"),
                ("夜晚模式", "night"), ("黑色", "night"),
                ("light mode", "light"), ("淺色模式", "light"),
                ("白色", "light"), ("櫻吹雪粉主題", "sakura"),
                ("Sakura Pink theme", "sakura"),
                ("theme-sakura", "sakura"),
                ({"id": "sakura"}, "sakura"),
                ({"主題": "夜晚"}, "night")):
            self.assertEqual(f.clean_theme_setting(value),
                             want, value)
            self.assertEqual(app.theme_id_or_none(value),
                             want, value)
        for value in ("junk", "", None, True, 1, {"id": "x"}):
            self.assertIsNone(f.clean_theme_setting(value),
                              value)

    def test_junk_canonical_does_not_block_twin(self):
        out = f.canonical_settings(
            {"theme": "junk", "主題": "dark mode"})
        self.assertEqual(out["theme"], "dark mode")
        out = f.canonical_settings(
            {"theme": "sakura", "主題": "night"})
        self.assertEqual(out["theme"], "sakura")
        out = f.canonical_settings(
            {"reduce_motion": "junk", "減少動畫": "開啟"})
        self.assertEqual(out["reduce_motion"], "開啟")

    def test_desktop_memory_and_switch(self):
        mem = app.clean_theme_memory(
            {"主題": "櫻吹雪粉", "淺色主題": "matcha",
             "夜晚主題": "ocean"})
        self.assertEqual(mem, {"theme": "sakura",
                               "theme_light": "matcha",
                               "theme_dark": "ocean"})
        self.assertTrue(f.appearance_switch_ok("開啟"))
        self.assertTrue(f.appearance_switch_ok("enabled"))
        self.assertFalse(f.appearance_switch_ok("junk"))
        self.assertTrue(f._reminder_switch_value("開啟"))

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const out = m.canonicalSettings(
  {"主題": "櫻吹雪粉", "淺色主題": "matcha",
   "夜晚主題": "ocean", "減少動畫": "開啟", "震動": false});
if (out.theme !== "櫻吹雪粉" ||
    out.theme_light !== "matcha" ||
    out.theme_dark !== "ocean" ||
    out.reduce_motion !== "開啟" ||
    out.haptics !== false || "主題" in out)
  throw new Error("alias " + JSON.stringify(out));
const twin = m.canonicalSettings(
  {theme: "junk", "主題": "dark mode"});
if (twin.theme !== "dark mode") throw new Error("twin");
for (const [v, want] of [["dark mode", "night"],
    ["深色模式", "night"], ["櫻吹雪粉主題", "sakura"],
    ["Sakura Pink theme", "sakura"],
    [{id: "sakura"}, "sakura"], ["junk", null]])
  if (m.themeIdOrNull(v) !== want) throw new Error(v);
const mem = m.cleanThemeMemory(
  {"主題": "櫻吹雪粉", "淺色主題": "matcha",
   "夜晚主題": "ocean"});
if (mem.theme !== "sakura" || mem.themeLight !== "matcha" ||
    mem.themeDark !== "ocean")
  throw new Error("memory " + JSON.stringify(mem));
const healed = m.healState(
  {decks: [{name: "d", cards: []}], theme: "junk",
   "主題": "櫻吹雪粉", "震動": "開啟"});
if (healed.theme !== "sakura" || healed.haptics !== true ||
    "主題" in healed)
  throw new Error("state " + JSON.stringify(healed));
if (m.cleanHaptics("開啟") !== true ||
    m.cleanHaptics("關閉") !== false)
  throw new Error("haptics words");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_first_paint_aliases(self):
        html = read("mobile", "index.html")
        self.assertIn('"深色模式": "night"', html)
        self.assertIn('saved["主題"]', html)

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
