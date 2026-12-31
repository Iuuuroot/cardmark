"""Local making kept, handed to Gemini first when linked.

Trial: the Make on this device button was not deleted.
When Gemini is linked (and, on mobile, online) it hands
the photo to the very same Gemini pipeline as the auto
button, so the result is exactly the Gemini result; no
link / offline / Gemini failure falls back once to
on-device reading, with a bypass flag so the fallback
cannot loop back into Gemini.  Copy says plainly the
photo is uploaded when linked.
"""
import json
import pathlib
import re
import subprocess
import types
import unittest
from unittest import mock

import flashdrill as f
import flashdrill_app as appmod

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
HTML = (ROOT / "mobile/index.html").read_text(
    encoding="utf-8")
APP = (ROOT / "flashdrill_app.py").read_text(
    encoding="utf-8")


class LocalHandsToGeminiTest(unittest.TestCase):
    def test_mobile_local_delegates_same_pipeline(self):
        handler = JS[JS.index('$("photo-local")'):
                     JS.index('$("photo-auto")')]
        # Kept, not deleted: on-device OCR still there.
        self.assertIn("TextDetector", handler)
        self.assertIn("localPhotoCards(photo, blocks, bands",
                      handler)
        # Linked + online -> the auto button itself, i.e.
        # the identical Gemini pipeline and result.
        self.assertIn("loadGeminiKeySecure()", handler)
        self.assertIn("navigator.onLine === false", handler)
        self.assertIn('getElementById("photo-auto").click()',
                      handler)
        self.assertIn("localBypassGeminiOnce", handler)

    def test_mobile_fallback_cannot_loop(self):
        auto = JS[JS.index('$("photo-auto")'):]
        fb = auto[auto.index("const fallbackLocal"):]
        fb = fb[:fb.index("};")]
        self.assertIn("localBypassGeminiOnce = true", fb)
        self.assertLess(
            fb.index("localBypassGeminiOnce = true"),
            fb.index("localBtn.click()"))

    def test_desktop_local_delegates_when_linked(self):
        calls = []
        fake = types.SimpleNamespace(
            _gemini_key=lambda: "key",
            _auto_photo_cards=lambda from_local=False:
                calls.append(from_local))
        appmod.FlashdrillApp._local_photo_cards(fake)
        self.assertEqual(calls, [True])

    def test_desktop_bypass_reads_on_computer(self):
        toasts = []
        entry = types.SimpleNamespace(get=lambda: "")
        fake = types.SimpleNamespace(
            _gemini_key=lambda: "key",
            _auto_photo_cards=lambda from_local=False:
                toasts.append("gemini"),
            _photo_image_path="photo.jpg",
            _photo_entries={"photo_question": entry,
                            "photo_answer": entry},
            _t=lambda k, **kw: k,
            _show_toast=toasts.append)
        with mock.patch.object(appmod.shutil, "which",
                               lambda _name: None):
            appmod.FlashdrillApp._local_photo_cards(
                fake, _bypass_gemini=True)
        self.assertEqual(toasts, ["photo_local_none"])

    def test_desktop_auto_failure_falls_back_once(self):
        self.assertIn("def _auto_photo_cards(self,",
                      APP)
        self.assertIn("from_local: bool = False", APP)
        self.assertEqual(
            APP.count("self._local_photo_cards(\n"
                      "                        "
                      "_bypass_gemini=True)"), 2)
        self.assertIn('"gemini_fallback_local"', APP)

    def test_copy_is_honest_both_platforms(self):
        for text in (JS, HTML, APP):
            self.assertIn(
                "成果跟「Gemini 自動做卡」一模一樣", text)
            self.assertNotIn("照片不會傳出去", text)
            self.assertNotIn("不想上傳就用本機做卡", text)
        for text in (JS, APP):
            self.assertIn(
                "exactly the same as Gemini auto-make",
                text)
            self.assertNotIn(
                "The photo never leaves this device", text)
            self.assertNotIn(
                "Make on this device (no key, no network)",
                text)

    def test_version_consistent(self):
        v = f.__version__
        self.assertTrue(re.fullmatch(r"3\.10\.\d+", v))
        self.assertEqual(json.loads(
            (ROOT / "package.json").read_text(
                encoding="utf-8"))["version"], v)
        for rel in ("pyproject.toml", "mobile/sw.js",
                    "mobile/app.js",
                    "installer/cardmark.iss"):
            self.assertIn(v, ROOT.joinpath(rel).read_text(
                encoding="utf-8"), rel)
        self.assertEqual(JS.count(f'app_version: "{v}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in text.splitlines()
                     if "- **v" in line][0]
            self.assertIn(f"v{v} —", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)
            self.assertEqual(
                text.count("- **v3.10."), 5, wf)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.639 local gemini tests OK",
            result.stdout)


if __name__ == "__main__":
    unittest.main()
