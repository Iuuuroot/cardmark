"""v3.10.642: local making never uploads; preview first.

The Make on this device button used to hand the photo to
Gemini when linked, contradicting its name.  Now it always
reads words only on this device; only the Gemini button
uploads.  Recognised cards open in an editable preview
with a plain may-be-misread warning; nothing is saved
until confirm.  Website download area synced to the
verified v3.10.641 release.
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
HTML = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")
DOCS = (ROOT / "docs/index.html").read_text(encoding="utf-8")


class LocalNeverUploadsTest(unittest.TestCase):
    def test_mobile_local_handler_has_no_gemini(self):
        handler = JS[JS.index('$("photo-local")'):
                     JS.index('$("photo-auto")')]
        self.assertIn("TextDetector", handler)
        self.assertIn("localPhotoCards(", handler)
        self.assertNotIn("loadGeminiKeySecure", handler)
        self.assertNotIn("photo-auto", handler)
        self.assertNotIn("fetch(", handler)
        self.assertIn("pendingLocalPreview", JS)
        self.assertIn('id="local-preview-sheet"', HTML)
        self.assertIn('id="local-preview-confirm"', HTML)

    def test_desktop_local_never_delegates(self):
        toasts, previews = [], []
        entry = types.SimpleNamespace(get=lambda: "")
        fake = types.SimpleNamespace(
            _gemini_key=lambda: "key",
            _auto_photo_cards=lambda from_local=False:
                toasts.append("gemini"),
            _preview_local_cards=previews.append,
            _photo_image_path="photo.jpg",
            _photo_entries={"photo_question": entry,
                            "photo_answer": entry},
            _t=lambda k, **kw: k,
            _show_toast=toasts.append)
        with mock.patch.object(appmod.shutil, "which",
                               lambda _n: None):
            appmod.FlashdrillApp._local_photo_cards(fake)
        self.assertEqual(toasts, ["photo_local_no_engine"])
        self.assertEqual(previews, [])

    def test_copy_plain_both_platforms(self):
        for text in (JS, HTML, APP):
            self.assertIn("本機做卡（不上傳）", text)
            self.assertNotIn("先給 Gemini 做", text)
            self.assertNotIn("Gemini first when linked", text)
        for text in (JS, APP):
            self.assertIn("Make on this device (no upload)",
                          text)
            self.assertIn("先確認辨識結果", text)
            self.assertIn("有些文字可能讀錯", text)

    def test_confidence_check(self):
        self.assertFalse(f.local_preview_needs_check(
            [{"q": "apple", "a": "蘋果"}]))
        self.assertTrue(f.local_preview_needs_check(
            [{"q": "____", "a": "蘋果"}]))
        self.assertTrue(f.local_preview_needs_check(
            [{"q": "a", "a": "蘋果"}]))
        self.assertTrue(f.local_preview_needs_check(
            [{"q": "###", "a": "蘋果"}]))
        self.assertFalse(f.local_preview_needs_check([]))

    def test_website_synced_to_v641(self):
        self.assertIn("v3.10.641", DOCS)
        self.assertNotIn("3.10.618", DOCS)
        for size in ("5.53 MB", "25.4 MB", "23.8 MB"):
            self.assertIn(size, DOCS)
        self.assertIn(
            "releases/tag/v3.10.641", DOCS)

    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        self.assertEqual(json.loads(
            (ROOT / "package.json").read_text(
                encoding="utf-8"))["version"], v)
        for rel in ("pyproject.toml", "mobile/sw.js",
                    "mobile/app.js", "installer/cardmark.iss",
                    "CHANGELOG.md"):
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
            "mobile v3.10.642 local preview tests OK",
            result.stdout)


if __name__ == "__main__":
    unittest.main()
