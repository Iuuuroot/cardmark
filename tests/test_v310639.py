"""v3.10.639 behaviour superseded by v3.10.642.

v639 handed the photo to Gemini from the local button when
linked; v642 reversed that because it contradicted the
button name.  Current truth is covered by test_v310642;
this file only guards that the old delegation stays gone.
"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")


class SupersededTest(unittest.TestCase):
    def test_old_delegation_gone(self):
        handler = JS[JS.index('$("photo-local")'):
                     JS.index('$("photo-auto")')]
        self.assertNotIn("loadGeminiKeySecure", handler)
        self.assertNotIn("localBypassGeminiOnce", JS)
        self.assertNotIn("先給 Gemini 做", JS + APP)


if __name__ == "__main__":
    unittest.main()
