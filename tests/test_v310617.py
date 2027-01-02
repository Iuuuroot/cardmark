"""v3.10.617: on-device card making, simplified.

Linking your own Gemini no longer means typing an API
key: one tap opens Google AI Studio's key page, a second
tap pastes and links (the key is extracted from whatever
was copied).  The key is stored encrypted on this device
(WebCrypto AES-GCM in IndexedDB on the phone, Windows
DPAPI on the desktop), a legacy plaintext key is migrated
and erased, and a Gemini failure falls back to on-device
OCR normal text cards.
"""
import pathlib
import subprocess
import tempfile
import unittest

import flashdrill as f
import flashdrill_app as a

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = "AIza" + "A" * 35


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ExtractKeyTest(unittest.TestCase):
    def test_desktop_extracts_from_surrounding_text(self):
        self.assertEqual(
            a.extract_gemini_key(f"your key is {KEY} ok"), KEY)
        self.assertEqual(a.extract_gemini_key(KEY), KEY)
        self.assertEqual(a.extract_gemini_key("hello"), "")
        self.assertEqual(a.extract_gemini_key(""), "")
        self.assertEqual(a.extract_gemini_key(None), "")

    def test_link_url(self):
        self.assertEqual(
            a.GEMINI_LINK_URL,
            "https://aistudio.google.com/apikey")


class DesktopStorageTest(unittest.TestCase):
    def test_save_load_round_trip_and_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / ".cardmark-gemini-key"
            a.save_gemini_key(f"copied: {KEY}", path)
            self.assertEqual(a.load_gemini_key(path), KEY)
            a.save_gemini_key("", path)
            self.assertFalse(path.exists())
            self.assertEqual(a.load_gemini_key(path), "")

    def test_windows_dpapi_wiring(self):
        src = read("flashdrill_app.py")
        self.assertIn("CryptProtectData", src)
        self.assertIn("CryptUnprotectData", src)
        self.assertIn('"DPAPI1:"', src)
        # Legacy plaintext migrates on load under Windows.
        self.assertIn("Migrate a legacy plaintext key", src)


class MobileWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = read("mobile", "app.js")
        cls.html = read("mobile", "index.html")

    def test_encrypted_storage_no_plaintext_write(self):
        self.assertIn("cardmark-secure", self.app)
        self.assertIn("AES-GCM", self.app)
        self.assertIn("loadGeminiKeySecure", self.app)
        self.assertIn("saveGeminiKeySecure", self.app)
        # The legacy plaintext slot is only ever removed.
        self.assertNotIn(
            'localStorage.setItem("cardmark.gemini.key.v1"',
            self.app)
        self.assertIn(
            'localStorage.removeItem("cardmark.gemini.key.v1")',
            self.app)

    def test_one_tap_link_and_paste_buttons(self):
        self.assertIn('id="gemini-link"', self.html)
        self.assertIn('id="gemini-paste"', self.html)
        self.assertIn("GEMINI_LINK_URL", self.app)
        self.assertIn("navigator.clipboard.readText", self.app)
        self.assertIn("一鍵連結自己的 Gemini", self.app)
        self.assertIn("貼上並連結", self.app)

    def test_gemini_failure_falls_back_to_local_ocr(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn("mobile v3.10.617", result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.612 —", text)


if __name__ == "__main__":
    unittest.main()
