"""v3.10.395: photo-card flows in plain words.

Both ways to make a card from a photo (Gemini online with
the user's key / on-device offline) checked: every Gemini
stop names the next step and points to on-device making,
and the cover/draw/crop hints say what happens.  Mobile
Apply-crop with nothing boxed and undo/clear with nothing
drawn used to be silent no-ops.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310395(unittest.TestCase):
    def test_gemini_stops_name_next_step_both_platforms(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        for text in ("Gemini 額度用完了，已停止，不會自動付費",
                     "Gemini Key 不能用（打錯或沒權限），已停止",
                     "Gemini 沒做成卡，照片還在",
                     "找不到可以切成卡的內容",
                     "還沒貼 Gemini Key"):
            self.assertIn(text, js)
            self.assertIn(text, app)
        # Mobile points at the on-device button right below.
        self.assertIn("改用下方「本機做卡」", js)
        # The old "notify the owner" wording is gone.
        for text in (js, app):
            self.assertNotIn("請通知管理者換帳號", text)
            self.assertNotIn("Notify the owner", text)

    def test_tool_hints_plain_words(self):
        js = read("mobile", "app.js")
        for text in ("拖曳框住答案，測驗時會先蓋住，翻面才看得到",
                     "圈重點、寫字都可以",
                     "框外會被切掉"):
            self.assertIn(text, js)
        self.assertIn("拖曳框住答案", read("mobile", "index.html"))

    def test_silent_photo_buttons_now_guide(self):
        js = read("mobile", "app.js")
        self.assertIn('toast(t("cropNone"))', js)
        self.assertIn("還沒框選範圍", js)
        self.assertEqual(js.count('toast(t("drawNone"))'), 2)
        self.assertIn("還沒畫任何東西", js)

    def test_version(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertIn(f"[{f.__version__}]", read("CHANGELOG.md"))
        self.assertIn(f'"{f.__version__}"',
                      read("package.json"))


if __name__ == "__main__":
    unittest.main()
